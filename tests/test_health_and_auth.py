from __future__ import annotations

from fastapi.testclient import TestClient

from app.db import InMemoryAlumniStore
from tests.conftest import auth_headers, seed_user


def test_health_and_cors(client: TestClient) -> None:
    resp = client.get("/health", headers={"Origin": "http://localhost:4200"})
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "jnvp-alumni-backend"}
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:4200"


def test_missing_or_invalid_jwt_returns_401(client: TestClient) -> None:
    assert client.get("/api/profiles/me").status_code == 401
    assert (
        client.get(
            "/api/profiles/me", headers={"Authorization": "Bearer invalid.jwt.here"}
        ).status_code
        == 401
    )


def test_onboarding_requires_dpdp_consent_and_blocks_self_promotion(client: TestClient) -> None:
    headers = auth_headers("user-new", "new@jnvp.org")

    # Missing consent -> 422
    no_consent = client.put(
        "/api/profiles/me",
        headers=headers,
        json={
            "full_name": "Dinesh Pallepogu",
            "batch_year": 2000,
            "house": "Nilgiri",
            "consent_accepted": False,
        },
    )
    assert no_consent.status_code == 422

    # Attempting to self-promote role/status -> rejected by extra="forbid" (422)
    self_promote = client.put(
        "/api/profiles/me",
        headers=headers,
        json={
            "full_name": "Dinesh Pallepogu",
            "batch_year": 2000,
            "consent_accepted": True,
            "role": "super_admin",
            "status": "approved",
        },
    )
    assert self_promote.status_code == 422

    # Valid onboarding -> pending member with hidden phone/email by default
    created = client.put(
        "/api/profiles/me",
        headers=headers,
        json={
            "full_name": "Dinesh Pallepogu",
            "batch_year": 2000,
            "house": "Nilgiri",
            "admission_no": "JNVP-2000-016",
            "phone": "+91 9000011111",
            "city": "Hyderabad",
            "profession": "Architect",
            "consent_accepted": True,
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["role"] == "member"
    assert body["status"] == "pending"
    assert body["consent_accepted_at"] is not None
    assert body["visibility"]["show_phone"] is False
    assert body["visibility"]["show_email"] is False
    assert body["visibility"]["show_address"] is False

    # GET /api/profiles/me returns own profile
    fetched = client.get("/api/profiles/me", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["full_name"] == "Dinesh Pallepogu"


def test_dpdp_delete_my_account_erases_profile_and_logs_audit(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(reset_store, user_id="u-erase", full_name="Erase Me", batch_year=2006)
    headers = auth_headers("u-erase")

    deleted = client.delete("/api/profiles/me", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    # Profile no longer exists
    assert client.get("/api/profiles/me", headers=headers).status_code == 404

    # Audit log recorded erasure
    assert any(
        entry.action == "account_deleted" and entry.target_id == "u-erase"
        for entry in reset_store.list_audit_logs()
    )
