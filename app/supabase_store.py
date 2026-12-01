from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import httpx

from app.models import (
    AppRole,
    AuditLogEntry,
    ContactMessageRequest,
    ContactMessageResponse,
    DirectoryProfile,
    EventCreateRequest,
    EventResponse,
    GalleryCreateRequest,
    GalleryResponse,
    PostCreateRequest,
    PostResponse,
    ProfileResponse,
    ProfileUpsertRequest,
    RsvpRequest,
    RsvpResponse,
    VisibilitySettings,
)


def _slugify(value: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned or str(uuid4())[:8]


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


class SupabaseAlumniStore:
    """Persistent Supabase Postgres store over PostgREST via httpx.

    Supports both legacy JWT `service_role` keys (`eyJ...`) and new Supabase
    secret keys (`sb_secret_...`).
    """

    def __init__(self, url: str, service_role_key: str) -> None:
        self.base_url = f"{url.rstrip('/')}/rest/v1"
        self.key = service_role_key.strip()
        self.headers: dict[str, str] = {
            "apikey": self.key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # Only attach Bearer header for legacy 3-part JWT service_role keys.
        # New `sb_secret_...` keys authenticate via `apikey` header alone.
        if self.key.count(".") == 2:
            self.headers["Authorization"] = f"Bearer {self.key}"

    def _request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any = None,
        prefer: str | None = None,
    ) -> list[dict[str, Any]]:
        headers = dict(self.headers)
        if prefer:
            headers["Prefer"] = prefer
        with httpx.Client(timeout=15.0) as client:
            resp = client.request(
                method,
                f"{self.base_url}/{table}",
                headers=headers,
                params=params,
                json=json_body,
            )
            if resp.status_code >= 400:
                raise RuntimeError(
                    f"Supabase PostgREST error {resp.status_code} on {method} /{table}: {resp.text}"
                )
            if not resp.content:
                return []
            data = resp.json()
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                return [data]
            return []

    def _to_profile_response(self, raw: dict[str, Any]) -> ProfileResponse:
        assigned_rows = self._request(
            "GET",
            "batch_reps",
            params={"select": "batch_year", "profile_id": f"eq.{raw['id']}"},
        )
        assigned = sorted(int(row["batch_year"]) for row in assigned_rows)
        return ProfileResponse(
            id=str(raw["id"]),
            full_name=str(raw["full_name"]),
            email=raw.get("email"),
            phone=raw.get("phone"),
            address=raw.get("address"),
            batch_year=int(raw["batch_year"]),
            house=raw.get("house"),
            admission_no=raw.get("admission_no"),
            city=raw.get("city"),
            country=raw.get("country") or "India",
            profession=raw.get("profession"),
            company=raw.get("company"),
            bio=raw.get("bio"),
            photo_url=raw.get("photo_url"),
            visibility=VisibilitySettings.model_validate(raw.get("visibility") or {}),
            role=raw.get("role", "member"),
            status=raw.get("status", "pending"),
            consent_accepted_at=_parse_dt(raw["consent_accepted_at"])
            if raw.get("consent_accepted_at")
            else None,
            approved_by=raw.get("approved_by"),
            approved_at=_parse_dt(raw["approved_at"]) if raw.get("approved_at") else None,
            assigned_batches=assigned,
        )

    def get_profile(self, user_id: str) -> ProfileResponse | None:
        rows = self._request(
            "GET",
            "profiles",
            params={"select": "*", "id": f"eq.{user_id}", "limit": "1"},
        )
        if not rows:
            return None
        return self._to_profile_response(rows[0])

    def upsert_profile(
        self, user_id: str, email_from_token: str | None, payload: ProfileUpsertRequest
    ) -> ProfileResponse:
        existing_rows = self._request(
            "GET",
            "profiles",
            params={"select": "*", "id": f"eq.{user_id}", "limit": "1"},
        )
        existing = existing_rows[0] if existing_rows else None
        now_iso = datetime.now(UTC).isoformat()

        if existing is None:
            if not payload.consent_accepted:
                raise ValueError("DPDP consent must be accepted before creating a profile")
            record: dict[str, Any] = {
                "id": user_id,
                "full_name": payload.full_name,
                "email": payload.email or email_from_token,
                "phone": payload.phone,
                "address": payload.address,
                "batch_year": payload.batch_year,
                "house": payload.house,
                "admission_no": payload.admission_no,
                "city": payload.city,
                "country": payload.country,
                "profession": payload.profession,
                "company": payload.company,
                "bio": payload.bio,
                "photo_url": payload.photo_url,
                "visibility": payload.visibility.model_dump(),
                "role": "member",
                "status": "pending",
                "consent_accepted_at": now_iso,
            }
            inserted = self._request(
                "POST", "profiles", json_body=record, prefer="return=representation"
            )
            return self._to_profile_response(inserted[0])

        update_data: dict[str, Any] = {
            "full_name": payload.full_name,
            "email": payload.email or existing.get("email") or email_from_token,
            "phone": payload.phone,
            "address": payload.address,
            "batch_year": payload.batch_year,
            "house": payload.house,
            "admission_no": payload.admission_no,
            "city": payload.city,
            "country": payload.country,
            "profession": payload.profession,
            "company": payload.company,
            "bio": payload.bio,
            "photo_url": payload.photo_url,
            "visibility": payload.visibility.model_dump(),
        }
        if payload.consent_accepted and not existing.get("consent_accepted_at"):
            update_data["consent_accepted_at"] = now_iso

        updated = self._request(
            "PATCH",
            "profiles",
            params={"id": f"eq.{user_id}"},
            json_body=update_data,
            prefer="return=representation",
        )
        return self._to_profile_response(updated[0])

    def delete_profile(self, user_id: str) -> bool:
        if self.get_profile(user_id) is None:
            return False
        self.record_audit(
            actor_id=None,
            action="account_deleted",
            target_type="profile",
            target_id=user_id,
            metadata={"reason": "dpdp_self_erasure"},
        )
        self._request("DELETE", "profiles", params={"id": f"eq.{user_id}"})
        return True

    def list_directory(
        self,
        *,
        batch_year: int | None = None,
        house: str | None = None,
        city: str | None = None,
        profession: str | None = None,
        q: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DirectoryProfile], int]:
        params: dict[str, str] = {"select": "*", "status": "eq.approved"}
        if batch_year is not None:
            params["batch_year"] = f"eq.{batch_year}"
        if house:
            params["house"] = f"eq.{house}"
        rows = self._request("GET", "profiles", params=params)

        q_lower = q.lower().strip() if q else None
        city_lower = city.lower().strip() if city else None
        prof_lower = profession.lower().strip() if profession else None

        results: list[DirectoryProfile] = []
        for raw in rows:
            vis = VisibilitySettings.model_validate(raw.get("visibility") or {})
            masked_city = raw.get("city") if vis.show_city else None
            masked_company = raw.get("company") if vis.show_company else None
            masked_bio = raw.get("bio") if vis.show_bio else None
            masked_phone = raw.get("phone") if vis.show_phone else None
            masked_email = raw.get("email") if vis.show_email else None
            masked_address = raw.get("address") if vis.show_address else None

            if city_lower and (not masked_city or city_lower not in masked_city.lower()):
                continue
            if prof_lower and (
                not raw.get("profession") or prof_lower not in str(raw["profession"]).lower()
            ):
                continue
            if q_lower:
                haystack = " ".join(
                    filter(
                        None,
                        [
                            raw.get("full_name"),
                            masked_city,
                            raw.get("profession"),
                            masked_company,
                            str(raw.get("batch_year")),
                            raw.get("house"),
                        ],
                    )
                ).lower()
                if q_lower not in haystack:
                    continue

            results.append(
                DirectoryProfile(
                    id=str(raw["id"]),
                    full_name=str(raw["full_name"]),
                    batch_year=int(raw["batch_year"]),
                    house=raw.get("house"),
                    city=masked_city,
                    country=raw.get("country") or "India",
                    profession=raw.get("profession"),
                    company=masked_company,
                    bio=masked_bio,
                    photo_url=raw.get("photo_url"),
                    phone=masked_phone,
                    email=masked_email,
                    address=masked_address,
                    role=raw.get("role", "member"),
                )
            )

        results.sort(key=lambda p: (p.batch_year, p.full_name.lower()))
        total = len(results)
        start = (page - 1) * page_size
        return results[start : start + page_size], total

    def get_assigned_batches(self, user_id: str) -> set[int]:
        rows = self._request(
            "GET",
            "batch_reps",
            params={"select": "batch_year", "profile_id": f"eq.{user_id}"},
        )
        return {int(row["batch_year"]) for row in rows}

    def list_pending_approvals(
        self, *, allowed_batches: set[int] | None = None
    ) -> list[ProfileResponse]:
        params: dict[str, str] = {"select": "*", "status": "eq.pending"}
        if allowed_batches is not None:
            if not allowed_batches:
                return []
            joined = ",".join(str(y) for y in sorted(allowed_batches))
            params["batch_year"] = f"in.({joined})"
        rows = self._request("GET", "profiles", params=params)
        items = [self._to_profile_response(row) for row in rows]
        items.sort(key=lambda p: (p.batch_year, p.full_name.lower()))
        return items

    def decide_approval(
        self,
        *,
        profile_id: str,
        actor_id: str,
        new_status: str,
        reason: str | None = None,
    ) -> ProfileResponse:
        target = self.get_profile(profile_id)
        if target is None:
            raise KeyError("Profile not found")
        updated = self._request(
            "PATCH",
            "profiles",
            params={"id": f"eq.{profile_id}"},
            json_body={
                "status": new_status,
                "approved_by": actor_id,
                "approved_at": datetime.now(UTC).isoformat(),
            },
            prefer="return=representation",
        )
        self.record_audit(
            actor_id=actor_id,
            action=f"profile_{new_status}",
            target_type="profile",
            target_id=profile_id,
            metadata={"batch_year": target.batch_year, "reason": reason},
        )
        return self._to_profile_response(updated[0])

    def update_role(
        self,
        *,
        profile_id: str,
        actor_id: str,
        role: AppRole,
        assigned_batches: list[int] | None = None,
    ) -> ProfileResponse:
        target = self.get_profile(profile_id)
        if target is None:
            raise KeyError("Profile not found")
        updated = self._request(
            "PATCH",
            "profiles",
            params={"id": f"eq.{profile_id}"},
            json_body={"role": role},
            prefer="return=representation",
        )
        if assigned_batches is not None:
            self._request("DELETE", "batch_reps", params={"profile_id": f"eq.{profile_id}"})
            if assigned_batches:
                rows = [{"batch_year": y, "profile_id": profile_id} for y in assigned_batches]
                self._request("POST", "batch_reps", json_body=rows)
        self.record_audit(
            actor_id=actor_id,
            action="role_updated",
            target_type="profile",
            target_id=profile_id,
            metadata={"role": role, "assigned_batches": assigned_batches or []},
        )
        return self._to_profile_response(updated[0])

    # Events & RSVPs
    def list_events(self) -> list[EventResponse]:
        ev_rows = self._request("GET", "events", params={"select": "*"})
        rsvp_rows = self._request("GET", "rsvps", params={"select": "event_id,guest_count"})
        counts: dict[str, int] = {}
        for r in rsvp_rows:
            eid = str(r["event_id"])
            counts[eid] = counts.get(eid, 0) + 1 + int(r.get("guest_count", 0))
        items = [
            EventResponse(
                id=str(raw["id"]),
                title=str(raw["title"]),
                category=str(raw.get("category", "Flagship Meet")),
                event_date=_parse_dt(raw["event_date"]),
                date_label=raw.get("date_label"),
                time_label=raw.get("time_label"),
                venue=str(raw["venue"]),
                organising_batch=raw.get("organising_batch"),
                rsvp_deadline=_parse_dt(raw["rsvp_deadline"])
                if raw.get("rsvp_deadline")
                else None,
                description=raw.get("description"),
                image_url=raw.get("image_url"),
                featured=bool(raw.get("featured", False)),
                rsvp_count=counts.get(str(raw["id"]), 0),
            )
            for raw in ev_rows
        ]
        items.sort(key=lambda e: (not e.featured, e.event_date))
        return items

    def get_event(self, event_id: str) -> EventResponse | None:
        rows = self._request(
            "GET", "events", params={"select": "*", "id": f"eq.{event_id}", "limit": "1"}
        )
        if not rows:
            return None
        raw = rows[0]
        rsvps = self._request(
            "GET", "rsvps", params={"select": "guest_count", "event_id": f"eq.{event_id}"}
        )
        count = sum(1 + int(r.get("guest_count", 0)) for r in rsvps)
        return EventResponse(
            id=str(raw["id"]),
            title=str(raw["title"]),
            category=str(raw.get("category", "Flagship Meet")),
            event_date=_parse_dt(raw["event_date"]),
            date_label=raw.get("date_label"),
            time_label=raw.get("time_label"),
            venue=str(raw["venue"]),
            organising_batch=raw.get("organising_batch"),
            rsvp_deadline=_parse_dt(raw["rsvp_deadline"]) if raw.get("rsvp_deadline") else None,
            description=raw.get("description"),
            image_url=raw.get("image_url"),
            featured=bool(raw.get("featured", False)),
            rsvp_count=count,
        )

    def create_event(self, actor_id: str, payload: EventCreateRequest) -> EventResponse:
        event_id = payload.id or _slugify(payload.title)
        if self.get_event(event_id) is not None:
            event_id = f"{event_id}-{str(uuid4())[:6]}"
        record: dict[str, Any] = {
            "id": event_id,
            "title": payload.title,
            "category": payload.category,
            "event_date": payload.event_date.isoformat(),
            "date_label": payload.date_label or payload.event_date.strftime("%b %d, %Y"),
            "time_label": payload.time_label or payload.event_date.strftime("%I:%M %p"),
            "venue": payload.venue,
            "organising_batch": payload.organising_batch,
            "rsvp_deadline": payload.rsvp_deadline.isoformat() if payload.rsvp_deadline else None,
            "description": payload.description,
            "image_url": payload.image_url or "/assets/gallery/Alumni_Invitation.jpg",
            "featured": payload.featured,
            "created_by": actor_id,
        }
        self._request("POST", "events", json_body=record, prefer="return=representation")
        self.record_audit(
            actor_id=actor_id,
            action="event_created",
            target_type="event",
            target_id=event_id,
            metadata={"title": payload.title},
        )
        created = self.get_event(event_id)
        assert created is not None
        return created

    def update_event(
        self, actor_id: str, event_id: str, payload: EventCreateRequest
    ) -> EventResponse:
        if self.get_event(event_id) is None:
            raise KeyError("Event not found")
        update_data: dict[str, Any] = {
            "title": payload.title,
            "category": payload.category,
            "event_date": payload.event_date.isoformat(),
            "date_label": payload.date_label or payload.event_date.strftime("%b %d, %Y"),
            "time_label": payload.time_label or payload.event_date.strftime("%I:%M %p"),
            "venue": payload.venue,
            "organising_batch": payload.organising_batch,
            "rsvp_deadline": payload.rsvp_deadline.isoformat() if payload.rsvp_deadline else None,
            "description": payload.description,
            "image_url": payload.image_url,
            "featured": payload.featured,
        }
        self._request("PATCH", "events", params={"id": f"eq.{event_id}"}, json_body=update_data)
        self.record_audit(
            actor_id=actor_id,
            action="event_updated",
            target_type="event",
            target_id=event_id,
            metadata={"title": payload.title},
        )
        updated = self.get_event(event_id)
        assert updated is not None
        return updated

    def delete_event(self, actor_id: str, event_id: str) -> bool:
        if self.get_event(event_id) is None:
            return False
        self._request("DELETE", "events", params={"id": f"eq.{event_id}"})
        self.record_audit(
            actor_id=actor_id,
            action="event_deleted",
            target_type="event",
            target_id=event_id,
            metadata={},
        )
        return True

    def upsert_rsvp(
        self, *, event_id: str, profile_id: str, payload: RsvpRequest
    ) -> RsvpResponse:
        event = self.get_event(event_id)
        if event is None:
            raise KeyError("Event not found")
        if event.rsvp_deadline and datetime.now(UTC) > event.rsvp_deadline:
            raise ValueError("RSVP deadline has passed for this event")
        rows = self._request(
            "POST",
            "rsvps",
            params={"on_conflict": "event_id,profile_id"},
            json_body={
                "event_id": event_id,
                "profile_id": profile_id,
                "guest_count": payload.guest_count,
                "notes": payload.notes,
            },
            prefer="resolution=merge-duplicates,return=representation",
        )
        row = rows[0]
        return RsvpResponse(
            id=str(row["id"]),
            event_id=str(row["event_id"]),
            profile_id=str(row["profile_id"]),
            guest_count=int(row["guest_count"]),
            notes=row.get("notes"),
        )

    def delete_rsvp(self, *, event_id: str, profile_id: str) -> bool:
        rows = self._request(
            "DELETE",
            "rsvps",
            params={"event_id": f"eq.{event_id}", "profile_id": f"eq.{profile_id}"},
            prefer="return=representation",
        )
        return bool(rows)

    def list_user_rsvps(self, profile_id: str) -> list[RsvpResponse]:
        rows = self._request(
            "GET", "rsvps", params={"select": "*", "profile_id": f"eq.{profile_id}"}
        )
        return [
            RsvpResponse(
                id=str(r["id"]),
                event_id=str(r["event_id"]),
                profile_id=str(r["profile_id"]),
                guest_count=int(r["guest_count"]),
                notes=r.get("notes"),
            )
            for r in rows
        ]

    # Posts
    def list_posts(self, *, include_unpublished: bool = False) -> list[PostResponse]:
        params: dict[str, str] = {"select": "*"}
        if not include_unpublished:
            params["published"] = "eq.true"
        rows = self._request("GET", "posts", params=params)
        items = [
            PostResponse(
                id=str(p["id"]),
                slug=str(p["slug"]),
                title=str(p["title"]),
                summary=p.get("summary"),
                body_markdown=str(p["body_markdown"]),
                pinned=bool(p.get("pinned", False)),
                published=bool(p.get("published", True)),
                author_id=p.get("author_id"),
                published_at=_parse_dt(p["published_at"]),
            )
            for p in rows
        ]
        items.sort(key=lambda p: (not p.pinned, -p.published_at.timestamp()))
        return items

    def create_post(self, actor_id: str, payload: PostCreateRequest) -> PostResponse:
        slug = payload.slug or _slugify(payload.title)
        existing = self._request("GET", "posts", params={"select": "id", "slug": f"eq.{slug}"})
        if existing:
            slug = f"{slug}-{str(uuid4())[:6]}"
        rows = self._request(
            "POST",
            "posts",
            json_body={
                "slug": slug,
                "title": payload.title,
                "summary": payload.summary,
                "body_markdown": payload.body_markdown,
                "pinned": payload.pinned,
                "published": payload.published,
                "author_id": actor_id,
            },
            prefer="return=representation",
        )
        p = rows[0]
        self.record_audit(
            actor_id=actor_id,
            action="post_created",
            target_type="post",
            target_id=str(p["id"]),
            metadata={"title": payload.title},
        )
        return PostResponse(
            id=str(p["id"]),
            slug=str(p["slug"]),
            title=str(p["title"]),
            summary=p.get("summary"),
            body_markdown=str(p["body_markdown"]),
            pinned=bool(p.get("pinned", False)),
            published=bool(p.get("published", True)),
            author_id=p.get("author_id"),
            published_at=_parse_dt(p["published_at"]),
        )

    def delete_post(self, actor_id: str, post_id: str) -> bool:
        rows = self._request(
            "DELETE",
            "posts",
            params={"id": f"eq.{post_id}"},
            prefer="return=representation",
        )
        if not rows:
            return False
        self.record_audit(
            actor_id=actor_id,
            action="post_deleted",
            target_type="post",
            target_id=post_id,
            metadata={},
        )
        return True

    # Galleries
    def list_galleries(self) -> list[GalleryResponse]:
        rows = self._request("GET", "galleries", params={"select": "*", "order": "created_at.desc"})
        return [
            GalleryResponse(
                id=str(g["id"]),
                event_id=g.get("event_id"),
                title=str(g["title"]),
                description=g.get("description"),
                album_url=str(g["album_url"]),
                cover_image_url=g.get("cover_image_url"),
                batch_year=g.get("batch_year"),
                created_at=_parse_dt(g["created_at"]),
            )
            for g in rows
        ]

    def create_gallery(self, actor_id: str, payload: GalleryCreateRequest) -> GalleryResponse:
        rows = self._request(
            "POST",
            "galleries",
            json_body={
                "event_id": payload.event_id,
                "title": payload.title,
                "description": payload.description,
                "album_url": payload.album_url,
                "cover_image_url": payload.cover_image_url or "/assets/gallery/Photo_2.jpg",
                "batch_year": payload.batch_year,
                "created_by": actor_id,
            },
            prefer="return=representation",
        )
        g = rows[0]
        self.record_audit(
            actor_id=actor_id,
            action="gallery_created",
            target_type="gallery",
            target_id=str(g["id"]),
            metadata={"title": payload.title},
        )
        return GalleryResponse(
            id=str(g["id"]),
            event_id=g.get("event_id"),
            title=str(g["title"]),
            description=g.get("description"),
            album_url=str(g["album_url"]),
            cover_image_url=g.get("cover_image_url"),
            batch_year=g.get("batch_year"),
            created_at=_parse_dt(g["created_at"]),
        )

    def delete_gallery(self, actor_id: str, gallery_id: str) -> bool:
        rows = self._request(
            "DELETE",
            "galleries",
            params={"id": f"eq.{gallery_id}"},
            prefer="return=representation",
        )
        if not rows:
            return False
        self.record_audit(
            actor_id=actor_id,
            action="gallery_deleted",
            target_type="gallery",
            target_id=gallery_id,
            metadata={},
        )
        return True

    # Contact Messages
    def create_contact_message(self, payload: ContactMessageRequest) -> ContactMessageResponse:
        rows = self._request(
            "POST",
            "contact_messages",
            json_body={
                "full_name": payload.full_name,
                "batch_year": payload.batch_year,
                "email": str(payload.email),
                "message": payload.message,
            },
            prefer="return=representation",
        )
        m = rows[0]
        return ContactMessageResponse(
            id=str(m["id"]),
            full_name=str(m["full_name"]),
            batch_year=m.get("batch_year"),
            email=str(m["email"]),
            message=str(m["message"]),
            created_at=_parse_dt(m["created_at"]),
        )

    def list_contact_messages(self) -> list[ContactMessageResponse]:
        rows = self._request(
            "GET", "contact_messages", params={"select": "*", "order": "created_at.desc"}
        )
        return [
            ContactMessageResponse(
                id=str(m["id"]),
                full_name=str(m["full_name"]),
                batch_year=m.get("batch_year"),
                email=str(m["email"]),
                message=str(m["message"]),
                created_at=_parse_dt(m["created_at"]),
            )
            for m in rows
        ]

    # Audit Logs
    def record_audit(
        self,
        *,
        actor_id: str | None,
        action: str,
        target_type: str,
        target_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLogEntry:
        rows = self._request(
            "POST",
            "audit_log",
            json_body={
                "actor_id": actor_id,
                "action": action,
                "target_type": target_type,
                "target_id": target_id,
                "metadata": metadata or {},
            },
            prefer="return=representation",
        )
        row = rows[0]
        return AuditLogEntry(
            id=str(row["id"]),
            actor_id=row.get("actor_id"),
            action=str(row["action"]),
            target_type=str(row["target_type"]),
            target_id=str(row["target_id"]),
            metadata=row.get("metadata") or {},
            created_at=_parse_dt(row["created_at"]),
        )

    def list_audit_logs(self, limit: int = 100) -> list[AuditLogEntry]:
        rows = self._request(
            "GET",
            "audit_log",
            params={"select": "*", "order": "created_at.desc", "limit": str(limit)},
        )
        return [
            AuditLogEntry(
                id=str(row["id"]),
                actor_id=row.get("actor_id"),
                action=str(row["action"]),
                target_type=str(row["target_type"]),
                target_id=str(row["target_id"]),
                metadata=row.get("metadata") or {},
                created_at=_parse_dt(row["created_at"]),
            )
            for row in rows
        ]
