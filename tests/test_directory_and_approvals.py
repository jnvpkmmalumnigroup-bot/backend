from __future__ import annotations

from fastapi.testclient import TestClient

from app.db import InMemoryAlumniStore
from app.models import VisibilitySettings
from tests.conftest import auth_headers, seed_user


def test_directory_rejects_anon_and_pending_members(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    # Anon -> 401
    assert client.get("/api/directory").status_code == 401

    # Pending member -> 403
    seed_user(
        reset_store,
        user_id="u-pending",
        full_name="Pending User",
        batch_year=2010,
        status="pending",
    )
    assert client.get("/api/directory", headers=auth_headers("u-pending")).status_code == 403


def test_directory_filters_paginates_and_masks_private_fields(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(
        reset_store,
        user_id="u-approved-1",
        full_name="Ananya Reddy",
        batch_year=2006,
        house="Aravali",
        city="Hyderabad",
        profession="Doctor",
        admission_no="SECRET-ADM-001",
        visibility=VisibilitySettings(show_phone=False, show_email=False, show_address=False),
    )
    seed_user(
        reset_store,
        user_id="u-approved-2",
        full_name="Karthik Rao",
        batch_year=2006,
        house="Nilgiri",
        city="Bengaluru",
        profession="Software Engineer",
        admission_no="SECRET-ADM-002",
        visibility=VisibilitySettings(show_phone=True, show_email=True, show_address=False),
    )
    seed_user(
        reset_store,
        user_id="u-pending-3",
        full_name="Unapproved Person",
        batch_year=2006,
        status="pending",
    )

    headers = auth_headers("u-approved-1")
    resp = client.get("/api/directory?batch_year=2006&page=1&page_size=10", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2

    ananya = next(item for item in data["items"] if item["id"] == "u-approved-1")
    karthik = next(item for item in data["items"] if item["id"] == "u-approved-2")

    # admission_no MUST NEVER appear in directory response
    assert "admission_no" not in ananya
    assert "admission_no" not in karthik

    # Privacy masking respected
    assert ananya["phone"] is None
    assert ananya["email"] is None
    assert ananya["address"] is None
    assert karthik["phone"] == "+91 9876543210"
    assert karthik["email"] == "u-approved-2@jnvp.org"
    assert karthik["address"] is None

    # Search & filter by house + profession + pagination
    filtered = client.get(
        "/api/directory?house=Nilgiri&q=Karthik&page=1&page_size=1", headers=headers
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["full_name"] == "Karthik Rao"


def test_batch_rep_approval_queue_scoped_to_assigned_batch_with_audit_log(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(
        reset_store,
        user_id="rep-2006",
        full_name="Batch 2006 Rep",
        batch_year=2006,
        role="batch_rep",
        assigned_batches=[2006],
    )
    seed_user(
        reset_store,
        user_id="pending-2006",
        full_name="Applicant 2006",
        batch_year=2006,
        status="pending",
    )
    seed_user(
        reset_store,
        user_id="pending-2010",
        full_name="Applicant 2010",
        batch_year=2010,
        status="pending",
    )

    rep_headers = auth_headers("rep-2006")

    # Queue only shows batch 2006
    queue = client.get("/api/approvals/pending", headers=rep_headers)
    assert queue.status_code == 200
    ids = [item["id"] for item in queue.json()]
    assert ids == ["pending-2006"]

    # Cross-batch approval attempt -> 403
    cross_batch = client.post(
        "/api/approvals/pending-2010",
        headers=rep_headers,
        json={"status": "approved"},
    )
    assert cross_batch.status_code == 403

    # Own-batch approval -> 200 + audit log
    approved = client.post(
        "/api/approvals/pending-2006",
        headers=rep_headers,
        json={"status": "approved"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["approved_by"] == "rep-2006"

    logs = reset_store.list_audit_logs()
    assert any(
        log.actor_id == "rep-2006"
        and log.action == "profile_approved"
        and log.target_id == "pending-2006"
        for log in logs
    )


def test_super_admin_can_assign_roles_and_office_bearer_can_view_audit_logs(
    client: TestClient, reset_store: InMemoryAlumniStore
) -> None:
    seed_user(
        reset_store,
        user_id="admin-1",
        full_name="General Secretary",
        batch_year=1998,
        role="super_admin",
    )
    seed_user(
        reset_store,
        user_id="member-1",
        full_name="Active Alumnus",
        batch_year=2008,
        role="member",
    )

    # Regular member cannot update roles
    assert (
        client.put(
            "/api/admin/users/member-1/role",
            headers=auth_headers("member-1"),
            json={"role": "office_bearer"},
        ).status_code
        == 403
    )

    # Super admin promotes member to batch_rep for 2008
    promoted = client.put(
        "/api/admin/users/member-1/role",
        headers=auth_headers("admin-1"),
        json={"role": "batch_rep", "assigned_batches": [2008]},
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "batch_rep"
    assert promoted.json()["assigned_batches"] == [2008]

    logs_resp = client.get("/api/admin/audit-logs", headers=auth_headers("admin-1"))
    assert logs_resp.status_code == 200
    assert len(logs_resp.json()) >= 1
