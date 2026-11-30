from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import InMemoryAlumniStore, get_store
from app.main import app
from app.models import AppRole, ProfileStatus, ProfileUpsertRequest, VisibilitySettings


@pytest.fixture(autouse=True)
def reset_store() -> Iterator[InMemoryAlumniStore]:
    store = get_store()
    store.reset()
    yield store
    store.reset()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def make_token(user_id: str, email: str = "alumni@jnvp.org") -> str:
    settings = get_settings()
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(UTC) + timedelta(hours=2),
    }
    return jwt.encode(payload, settings.supabase_jwt_secret, algorithm="HS256")


def auth_headers(user_id: str, email: str = "alumni@jnvp.org") -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(user_id, email)}"}


def seed_user(
    store: InMemoryAlumniStore,
    *,
    user_id: str,
    full_name: str,
    batch_year: int,
    role: AppRole = "member",
    status: ProfileStatus = "approved",
    house: str | None = "Aravali",
    city: str | None = "Hyderabad",
    profession: str | None = "Software Engineer",
    company: str | None = "Tech Corp",
    phone: str | None = "+91 9876543210",
    email: str | None = None,
    admission_no: str | None = "ADM-1999-042",
    visibility: VisibilitySettings | None = None,
    assigned_batches: list[int] | None = None,
) -> None:
    store.upsert_profile(
        user_id,
        email or f"{user_id}@jnvp.org",
        ProfileUpsertRequest(
            full_name=full_name,
            email=email or f"{user_id}@jnvp.org",
            phone=phone,
            address="Palair Road, Khammam",
            batch_year=batch_year,
            house=house,  # type: ignore[arg-type]
            admission_no=admission_no,
            city=city,
            country="India",
            profession=profession,
            company=company,
            bio="Proud Navodayan",
            visibility=visibility or VisibilitySettings(),
            consent_accepted=True,
        ),
    )
    store.profiles[user_id]["role"] = role
    store.profiles[user_id]["status"] = status
    if assigned_batches:
        store.assign_batch_rep(user_id, assigned_batches)
