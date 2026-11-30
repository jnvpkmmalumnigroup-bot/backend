from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.config import get_settings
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


def _seed_events() -> dict[str, dict[str, Any]]:
    raw: list[dict[str, Any]] = [
        {
            "id": "alumni-meet-2025",
            "title": "JNVP Palair Alumni Meet",
            "category": "Flagship Meet",
            "event_date": datetime(2026, 12, 6, 4, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "10:00 AM",
            "venue": "JNV Palair Campus",
            "organising_batch": 2000,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "Let's come together and relive the memories! Grand annual reunion "
                "celebrating generations of Navodayan camaraderie."
            ),
            "image_url": "/assets/gallery/Alumni_Invitation.jpg",
            "featured": True,
        },
        {
            "id": "health-camp",
            "title": "Alumni Medical & Health Camp",
            "category": "Community Service",
            "event_date": datetime(2026, 12, 6, 4, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "10:00 AM",
            "venue": "Admission Block, Palair Campus",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "Comprehensive health checkups and specialist consultations organized "
                "by alumni doctors for students and staff."
            ),
            "image_url": "/assets/gallery/Event_HealthCamp.jpg",
            "featured": False,
        },
        {
            "id": "sports-meet",
            "title": "Inter-Batch Sports Meet",
            "category": "Athletics",
            "event_date": datetime(2026, 12, 6, 4, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "10:00 AM",
            "venue": "School Grounds",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "Friendly yet spirited volleyball, cricket, and athletics matches across "
                "batches on our iconic school grounds."
            ),
            "image_url": "/assets/gallery/Event_Sports.jpg",
            "featured": False,
        },
        {
            "id": "zumba-session",
            "title": "Morning Fitness & Zumba",
            "category": "Wellness",
            "event_date": datetime(2026, 12, 6, 4, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "10:00 AM",
            "venue": "Football Ground",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "High-energy group Zumba and wellness session bringing alumni families "
                "together on the football field."
            ),
            "image_url": "/assets/gallery/Event_Zumba.jpg",
            "featured": False,
        },
        {
            "id": "career-guidance",
            "title": "Career Guidance & Mentorship",
            "category": "Mentorship",
            "event_date": datetime(2026, 12, 6, 12, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "06:00 PM",
            "venue": "MP Hall, JNV Palair",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "Interactive career panels and guidance sessions by senior alumni across "
                "civil services, medicine, engineering, and arts."
            ),
            "image_url": "/assets/gallery/Event_Career.jpg",
            "featured": False,
        },
        {
            "id": "cultural-night",
            "title": "Grand Cultural Programme",
            "category": "Cultural",
            "event_date": datetime(2026, 12, 6, 12, 30, tzinfo=UTC),
            "date_label": "Dec 06, 2025",
            "time_label": "06:00 PM",
            "venue": "Grand Dais",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
            "description": (
                "An unforgettable evening of music, dance performances, nostalgic stories, "
                "and alumni felicitations."
            ),
            "image_url": "/assets/gallery/Event_Cultural.jpg",
            "featured": False,
        },
        {
            "id": "campus-run",
            "title": "JNVP Heritage Campus Run",
            "category": "Athletics",
            "event_date": datetime(2026, 12, 7, 1, 30, tzinfo=UTC),
            "date_label": "Dec 07, 2025",
            "time_label": "07:00 AM",
            "venue": "JNV Campus Trail",
            "organising_batch": None,
            "rsvp_deadline": datetime(2026, 12, 6, 14, 0, tzinfo=UTC),
            "description": (
                "Sunrise solidarity marathon around the scenic Palair campus pathways "
                "celebrating fitness and unity."
            ),
            "image_url": "/assets/gallery/Event_CampusRun.jpg",
            "featured": False,
        },
    ]
    return {item["id"]: item for item in raw}


def _seed_posts() -> dict[str, dict[str, Any]]:
    now = datetime.now(UTC)
    p1_id = "post-welcome-jnvp"
    p2_id = "post-batch-rollout"
    return {
        p1_id: {
            "id": p1_id,
            "slug": "welcome-to-jnvp-alumni-portal",
            "title": "Welcome to the Official JNVP Palair Alumni Portal",
            "summary": (
                "Verified alumni directory, batch-rep approvals, event RSVPs, and photo "
                "archives — built for all 2,400+ Navodayans."
            ),
            "body_markdown": (
                "## Together Forever — Now Online\n\n"
                "We are delighted to launch the official **JNV Palair Khammam Alumni "
                "Association Portal**.\n\n"
                "- **Verified Directory**: Privacy-first contact visibility.\n"
                "- **Batch-Rep Verification**: Trusted approval by your own batch reps.\n"
                "- **Events & RSVPs**: Register with family guest counts.\n"
            ),
            "pinned": True,
            "published": True,
            "author_id": None,
            "published_at": now,
        },
        p2_id: {
            "id": p2_id,
            "slug": "batch-by-batch-onboarding-schedule",
            "title": "Batch-by-Batch Alumni Onboarding Schedule",
            "summary": "Rolling out 3–4 batches per week via official batch WhatsApp groups.",
            "body_markdown": (
                "## Smooth Onboarding for ~2,400 Alumni\n\n"
                "Sign up using **Google Sign-In** (recommended) or Magic Link, fill in "
                "your profile, and your Batch Rep will verify your membership.\n"
            ),
            "pinned": False,
            "published": True,
            "author_id": None,
            "published_at": now,
        },
    }


def _seed_galleries() -> dict[str, dict[str, Any]]:
    now = datetime.now(UTC)
    g1_id = "gallery-milan-2025"
    g2_id = "gallery-cultural-night"
    return {
        g1_id: {
            "id": g1_id,
            "event_id": "alumni-meet-2025",
            "title": "Milan 2025 — Official Google Photos Highlight Album",
            "description": "Curated high-resolution highlights from Day 1 & Day 2 of the Alumni Meet.",
            "album_url": "https://photos.google.com/",
            "cover_image_url": "/assets/gallery/Photo_2.jpg",
            "batch_year": 2000,
            "created_at": now,
        },
        g2_id: {
            "id": g2_id,
            "event_id": "cultural-night",
            "title": "Cultural Evening & Stage Felicitations Album",
            "description": "Music, dance performances, and Silver Jubilee felicitations.",
            "album_url": "https://photos.google.com/",
            "cover_image_url": "/assets/gallery/Event_Cultural.jpg",
            "batch_year": None,
            "created_at": now,
        },
    }


class InMemoryAlumniStore:
    """Thread-safe-enough in-memory store mirroring Supabase schema & privacy rules."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.profiles: dict[str, dict[str, Any]] = {}
        self.batch_reps: dict[str, set[int]] = {}
        self.events: dict[str, dict[str, Any]] = _seed_events()
        self.rsvps: dict[tuple[str, str], dict[str, Any]] = {}
        self.posts: dict[str, dict[str, Any]] = _seed_posts()
        self.galleries: dict[str, dict[str, Any]] = _seed_galleries()
        self.contact_messages: list[dict[str, Any]] = []
        self.audit_logs: list[dict[str, Any]] = []

    def _to_profile_response(self, raw: dict[str, Any]) -> ProfileResponse:
        assigned = sorted(self.batch_reps.get(raw["id"], set()))
        return ProfileResponse(
            **{
                **raw,
                "visibility": VisibilitySettings.model_validate(raw.get("visibility", {})),
                "assigned_batches": assigned,
            }
        )

    def get_profile(self, user_id: str) -> ProfileResponse | None:
        raw = self.profiles.get(user_id)
        return self._to_profile_response(raw) if raw else None

    def upsert_profile(
        self, user_id: str, email_from_token: str | None, payload: ProfileUpsertRequest
    ) -> ProfileResponse:
        existing = self.profiles.get(user_id)
        now = datetime.now(UTC)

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
                "consent_accepted_at": now,
                "approved_by": None,
                "approved_at": None,
            }
            self.profiles[user_id] = record
            return self._to_profile_response(record)

        # Preserve immutable privilege fields (role, status, approved_by, approved_at)
        existing.update(
            {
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
        )
        if payload.consent_accepted and not existing.get("consent_accepted_at"):
            existing["consent_accepted_at"] = now
        return self._to_profile_response(existing)

    def delete_profile(self, user_id: str) -> bool:
        existed = user_id in self.profiles
        if not existed:
            return False
        self.profiles.pop(user_id, None)
        self.batch_reps.pop(user_id, None)
        keys_to_remove = [key for key in self.rsvps if key[1] == user_id]
        for key in keys_to_remove:
            self.rsvps.pop(key, None)
        self.record_audit(
            actor_id=user_id,
            action="account_deleted",
            target_type="profile",
            target_id=user_id,
            metadata={"reason": "dpdp_self_erasure"},
        )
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
        results: list[DirectoryProfile] = []
        q_lower = q.lower().strip() if q else None
        city_lower = city.lower().strip() if city else None
        prof_lower = profession.lower().strip() if profession else None

        for raw in self.profiles.values():
            if raw["status"] != "approved":
                continue
            if batch_year is not None and raw["batch_year"] != batch_year:
                continue
            if house and raw.get("house") != house:
                continue

            vis = VisibilitySettings.model_validate(raw.get("visibility", {}))
            masked_city = raw.get("city") if vis.show_city else None
            masked_company = raw.get("company") if vis.show_company else None
            masked_bio = raw.get("bio") if vis.show_bio else None
            masked_phone = raw.get("phone") if vis.show_phone else None
            masked_email = raw.get("email") if vis.show_email else None
            masked_address = raw.get("address") if vis.show_address else None

            if city_lower and (not masked_city or city_lower not in masked_city.lower()):
                continue
            if prof_lower and (
                not raw.get("profession") or prof_lower not in raw["profession"].lower()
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
                    id=raw["id"],
                    full_name=raw["full_name"],
                    batch_year=raw["batch_year"],
                    house=raw.get("house"),
                    city=masked_city,
                    country=raw.get("country", "India"),
                    profession=raw.get("profession"),
                    company=masked_company,
                    bio=masked_bio,
                    photo_url=raw.get("photo_url"),
                    phone=masked_phone,
                    email=masked_email,
                    address=masked_address,
                    role=raw["role"],
                )
            )

        results.sort(key=lambda p: (p.batch_year, p.full_name.lower()))
        total = len(results)
        start = (page - 1) * page_size
        end = start + page_size
        return results[start:end], total

    def get_assigned_batches(self, user_id: str) -> set[int]:
        return set(self.batch_reps.get(user_id, set()))

    def assign_batch_rep(self, user_id: str, batch_years: list[int]) -> None:
        self.batch_reps[user_id] = set(batch_years)

    def list_pending_approvals(
        self, *, allowed_batches: set[int] | None = None
    ) -> list[ProfileResponse]:
        items: list[ProfileResponse] = []
        for raw in self.profiles.values():
            if raw["status"] != "pending":
                continue
            if allowed_batches is not None and raw["batch_year"] not in allowed_batches:
                continue
            items.append(self._to_profile_response(raw))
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
        raw = self.profiles.get(profile_id)
        if raw is None:
            raise KeyError("Profile not found")
        raw["status"] = new_status
        raw["approved_by"] = actor_id
        raw["approved_at"] = datetime.now(UTC)
        self.record_audit(
            actor_id=actor_id,
            action=f"profile_{new_status}",
            target_type="profile",
            target_id=profile_id,
            metadata={"batch_year": raw["batch_year"], "reason": reason},
        )
        return self._to_profile_response(raw)

    def update_role(
        self,
        *,
        profile_id: str,
        actor_id: str,
        role: AppRole,
        assigned_batches: list[int] | None = None,
    ) -> ProfileResponse:
        raw = self.profiles.get(profile_id)
        if raw is None:
            raise KeyError("Profile not found")
        raw["role"] = role
        if assigned_batches is not None:
            self.batch_reps[profile_id] = set(assigned_batches)
        self.record_audit(
            actor_id=actor_id,
            action="role_updated",
            target_type="profile",
            target_id=profile_id,
            metadata={"role": role, "assigned_batches": assigned_batches or []},
        )
        return self._to_profile_response(raw)

    # Events & RSVPs
    def list_events(self) -> list[EventResponse]:
        items: list[EventResponse] = []
        for raw in self.events.values():
            count = sum(
                1 + r["guest_count"] for (ev_id, _), r in self.rsvps.items() if ev_id == raw["id"]
            )
            items.append(EventResponse(**raw, rsvp_count=count))
        items.sort(key=lambda e: (not e.featured, e.event_date))
        return items

    def get_event(self, event_id: str) -> EventResponse | None:
        raw = self.events.get(event_id)
        if not raw:
            return None
        count = sum(
            1 + r["guest_count"] for (ev_id, _), r in self.rsvps.items() if ev_id == event_id
        )
        return EventResponse(**raw, rsvp_count=count)

    def create_event(self, actor_id: str, payload: EventCreateRequest) -> EventResponse:
        event_id = payload.id or _slugify(payload.title)
        if event_id in self.events:
            event_id = f"{event_id}-{str(uuid4())[:6]}"
        record: dict[str, Any] = {
            "id": event_id,
            "title": payload.title,
            "category": payload.category,
            "event_date": payload.event_date,
            "date_label": payload.date_label or payload.event_date.strftime("%b %d, %Y"),
            "time_label": payload.time_label or payload.event_date.strftime("%I:%M %p"),
            "venue": payload.venue,
            "organising_batch": payload.organising_batch,
            "rsvp_deadline": payload.rsvp_deadline,
            "description": payload.description,
            "image_url": payload.image_url or "/assets/gallery/Alumni_Invitation.jpg",
            "featured": payload.featured,
        }
        self.events[event_id] = record
        self.record_audit(
            actor_id=actor_id,
            action="event_created",
            target_type="event",
            target_id=event_id,
            metadata={"title": payload.title},
        )
        return EventResponse(**record, rsvp_count=0)

    def update_event(
        self, actor_id: str, event_id: str, payload: EventCreateRequest
    ) -> EventResponse:
        if event_id not in self.events:
            raise KeyError("Event not found")
        record = self.events[event_id]
        record.update(
            {
                "title": payload.title,
                "category": payload.category,
                "event_date": payload.event_date,
                "date_label": payload.date_label or payload.event_date.strftime("%b %d, %Y"),
                "time_label": payload.time_label or payload.event_date.strftime("%I:%M %p"),
                "venue": payload.venue,
                "organising_batch": payload.organising_batch,
                "rsvp_deadline": payload.rsvp_deadline,
                "description": payload.description,
                "image_url": payload.image_url or record.get("image_url"),
                "featured": payload.featured,
            }
        )
        self.record_audit(
            actor_id=actor_id,
            action="event_updated",
            target_type="event",
            target_id=event_id,
            metadata={"title": payload.title},
        )
        result = self.get_event(event_id)
        assert result is not None
        return result

    def delete_event(self, actor_id: str, event_id: str) -> bool:
        if event_id not in self.events:
            return False
        self.events.pop(event_id)
        for key in [k for k in self.rsvps if k[0] == event_id]:
            self.rsvps.pop(key, None)
        self.record_audit(
            actor_id=actor_id,
            action="event_deleted",
            target_type="event",
            target_id=event_id,
            metadata={},
        )
        return True

    def upsert_rsvp(self, *, event_id: str, profile_id: str, payload: RsvpRequest) -> RsvpResponse:
        event = self.events.get(event_id)
        if not event:
            raise KeyError("Event not found")
        deadline: datetime | None = event.get("rsvp_deadline")
        if deadline and datetime.now(UTC) > deadline:
            raise ValueError("RSVP deadline has passed for this event")
        key = (event_id, profile_id)
        existing = self.rsvps.get(key)
        rsvp_id = existing["id"] if existing else str(uuid4())
        record: dict[str, Any] = {
            "id": rsvp_id,
            "event_id": event_id,
            "profile_id": profile_id,
            "guest_count": payload.guest_count,
            "notes": payload.notes,
        }
        self.rsvps[key] = record
        return RsvpResponse(**record)

    def delete_rsvp(self, *, event_id: str, profile_id: str) -> bool:
        return self.rsvps.pop((event_id, profile_id), None) is not None

    def list_user_rsvps(self, profile_id: str) -> list[RsvpResponse]:
        return [RsvpResponse(**r) for (_, pid), r in self.rsvps.items() if pid == profile_id]

    # Posts
    def list_posts(self, *, include_unpublished: bool = False) -> list[PostResponse]:
        items = [
            PostResponse(**p)
            for p in self.posts.values()
            if include_unpublished or p.get("published", True)
        ]
        items.sort(key=lambda p: (not p.pinned, -p.published_at.timestamp()))
        return items

    def create_post(self, actor_id: str, payload: PostCreateRequest) -> PostResponse:
        post_id = str(uuid4())
        slug = payload.slug or _slugify(payload.title)
        if any(p["slug"] == slug for p in self.posts.values()):
            slug = f"{slug}-{post_id[:6]}"
        record: dict[str, Any] = {
            "id": post_id,
            "slug": slug,
            "title": payload.title,
            "summary": payload.summary,
            "body_markdown": payload.body_markdown,
            "pinned": payload.pinned,
            "published": payload.published,
            "author_id": actor_id,
            "published_at": datetime.now(UTC),
        }
        self.posts[post_id] = record
        self.record_audit(
            actor_id=actor_id,
            action="post_created",
            target_type="post",
            target_id=post_id,
            metadata={"title": payload.title},
        )
        return PostResponse(**record)

    def delete_post(self, actor_id: str, post_id: str) -> bool:
        if post_id not in self.posts:
            return False
        self.posts.pop(post_id)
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
        items = [GalleryResponse(**g) for g in self.galleries.values()]
        items.sort(key=lambda g: -g.created_at.timestamp())
        return items

    def create_gallery(self, actor_id: str, payload: GalleryCreateRequest) -> GalleryResponse:
        gallery_id = str(uuid4())
        record: dict[str, Any] = {
            "id": gallery_id,
            "event_id": payload.event_id,
            "title": payload.title,
            "description": payload.description,
            "album_url": payload.album_url,
            "cover_image_url": payload.cover_image_url or "/assets/gallery/Photo_2.jpg",
            "batch_year": payload.batch_year,
            "created_at": datetime.now(UTC),
        }
        self.galleries[gallery_id] = record
        self.record_audit(
            actor_id=actor_id,
            action="gallery_created",
            target_type="gallery",
            target_id=gallery_id,
            metadata={"title": payload.title},
        )
        return GalleryResponse(**record)

    def delete_gallery(self, actor_id: str, gallery_id: str) -> bool:
        if gallery_id not in self.galleries:
            return False
        self.galleries.pop(gallery_id)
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
        record: dict[str, Any] = {
            "id": str(uuid4()),
            "full_name": payload.full_name,
            "batch_year": payload.batch_year,
            "email": str(payload.email),
            "message": payload.message,
            "created_at": datetime.now(UTC),
        }
        self.contact_messages.insert(0, record)
        return ContactMessageResponse(**record)

    def list_contact_messages(self) -> list[ContactMessageResponse]:
        return [ContactMessageResponse(**m) for m in self.contact_messages]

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
        record: dict[str, Any] = {
            "id": str(uuid4()),
            "actor_id": actor_id,
            "action": action,
            "target_type": target_type,
            "target_id": target_id,
            "metadata": metadata or {},
            "created_at": datetime.now(UTC),
        }
        self.audit_logs.insert(0, record)
        return AuditLogEntry(**record)

    def list_audit_logs(self, limit: int = 100) -> list[AuditLogEntry]:
        return [AuditLogEntry(**entry) for entry in self.audit_logs[:limit]]


_store_singleton = InMemoryAlumniStore()
_supabase_store_singleton: Any = None


def get_store() -> Any:
    global _supabase_store_singleton
    settings = get_settings()
    if settings.use_supabase:
        if _supabase_store_singleton is None:
            from app.supabase_store import SupabaseAlumniStore

            _supabase_store_singleton = SupabaseAlumniStore(
                settings.supabase_url, settings.supabase_service_role_key
            )
        return _supabase_store_singleton
    return _store_singleton
