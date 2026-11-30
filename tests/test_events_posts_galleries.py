from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.db import InMemoryAlumniStore
from app.main import app
from app.services.email import EmailService, get_email_service
from tests.conftest import auth_headers, seed_user


def test_public_events_list_contains_all_seven_seeded_events(client: TestClient) -> None:
    resp = client.get("/api/events")
    assert resp.status_code == 200
    events = resp.json()
    assert len(events) == 7
    assert any(ev["id"] == "alumni-meet-2025" for ev in events)


def test_rsvp_flow_deadline_validation_and_email_confirmation(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(reset_store, user_id="u-rsvp", full_name="Ravi Kumar", batch_year=2002)

    mock_email = EmailService()
    mock_email.send_rsvp_confirmation = AsyncMock(return_value=True)  # type: ignore[method-assign]
    app.dependency_overrides[get_email_service] = lambda: mock_email
    try:
        headers = auth_headers("u-rsvp")

        # Invalid guest_count (>10) -> 422
        bad = client.post(
            "/api/events/alumni-meet-2025/rsvp",
            headers=headers,
            json={"guest_count": 15},
        )
        assert bad.status_code == 422

        # Valid RSVP -> 200 & triggers confirmation email
        ok = client.post(
            "/api/events/alumni-meet-2025/rsvp",
            headers=headers,
            json={"guest_count": 2, "notes": "Coming with family"},
        )
        assert ok.status_code == 200
        assert ok.json()["guest_count"] == 2
        mock_email.send_rsvp_confirmation.assert_awaited_once()

        # My RSVPs lists it
        my_rsvps = client.get("/api/events/my-rsvps", headers=headers)
        assert my_rsvps.status_code == 200
        assert len(my_rsvps.json()) == 1

        # Cancel RSVP -> 200
        cancelled = client.delete("/api/events/alumni-meet-2025/rsvp", headers=headers)
        assert cancelled.status_code == 200

        # Expired deadline -> 400
        reset_store.events["alumni-meet-2025"]["rsvp_deadline"] = datetime.now(UTC) - timedelta(
            days=1
        )
        late = client.post(
            "/api/events/alumni-meet-2025/rsvp",
            headers=headers,
            json={"guest_count": 0},
        )
        assert late.status_code == 400
    finally:
        app.dependency_overrides.clear()


def test_office_bearer_crud_on_events_posts_galleries_and_public_contact(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(
        reset_store,
        user_id="ob-1",
        full_name="Secretary",
        batch_year=1996,
        role="office_bearer",
    )
    seed_user(reset_store, user_id="m-1", full_name="Regular Member", batch_year=2005)

    ob_headers = auth_headers("ob-1")
    m_headers = auth_headers("m-1")

    # Regular member forbidden from creating event/post/gallery
    assert (
        client.post(
            "/api/admin/events",
            headers=m_headers,
            json={
                "title": "Unauthorized Event",
                "event_date": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
                "venue": "Campus",
            },
        ).status_code
        == 403
    )

    # Office bearer creates event, post, gallery
    ev = client.post(
        "/api/admin/events",
        headers=ob_headers,
        json={
            "title": "Silver Jubilee Batch 16 Meet",
            "category": "Flagship Meet",
            "event_date": (datetime.now(UTC) + timedelta(days=45)).isoformat(),
            "venue": "JNV Palair Campus",
            "organising_batch": 2006,
        },
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    post = client.post(
        "/api/admin/posts",
        headers=ob_headers,
        json={
            "title": "Annual General Body Meeting Notice",
            "summary": "AGM scheduled for December.",
            "body_markdown": "## Agenda\n- Election of office bearers",
            "pinned": True,
        },
    )
    assert post.status_code == 201
    post_id = post.json()["id"]

    gallery = client.post(
        "/api/admin/galleries",
        headers=ob_headers,
        json={
            "event_id": ev_id,
            "title": "Silver Jubilee Photos",
            "album_url": "https://photos.app.goo.gl/example",
            "batch_year": 2006,
        },
    )
    assert gallery.status_code == 201
    gallery_id = gallery.json()["id"]

    # Public reads succeed
    assert len(client.get("/api/posts").json()) >= 3
    assert len(client.get("/api/galleries").json()) >= 3

    # Public contact submission + admin read
    contact = client.post(
        "/api/contact",
        json={
            "full_name": "Dinesh Pallepogu",
            "batch_year": "2000",
            "email": "dinesh@example.com",
            "message": "Happy to volunteer for the reunion!",
        },
    )
    assert contact.status_code == 201
    inbox = client.get("/api/admin/contact", headers=ob_headers)
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1

    # Cleanup deletes work
    assert (
        client.delete(f"/api/admin/galleries/{gallery_id}", headers=ob_headers).status_code == 200
    )
    assert client.delete(f"/api/admin/posts/{post_id}", headers=ob_headers).status_code == 200
    assert client.delete(f"/api/admin/events/{ev_id}", headers=ob_headers).status_code == 200
