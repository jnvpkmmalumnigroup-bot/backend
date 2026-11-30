from __future__ import annotations

from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.db import InMemoryAlumniStore, get_store
from app.models import ProfileResponse

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    email: str | None
    profile: ProfileResponse | None


def decode_supabase_jwt(token: str) -> dict[str, object]:
    settings = get_settings()
    try:
        payload: dict[str, object] = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token missing subject",
        )
    return payload


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    store: InMemoryAlumniStore = Depends(get_store),
) -> AuthenticatedUser:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_supabase_jwt(credentials.credentials)
    user_id = str(payload["sub"])
    raw_email = payload.get("email")
    email = str(raw_email) if isinstance(raw_email, str) else None
    profile = store.get_profile(user_id)
    return AuthenticatedUser(user_id=user_id, email=email, profile=profile)


def require_approved_member(
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    if user.profile is None or user.profile.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approved alumni membership required",
        )
    return user


def require_batch_rep_or_above(
    user: AuthenticatedUser = Depends(require_approved_member),
) -> AuthenticatedUser:
    assert user.profile is not None
    if user.profile.role not in ("batch_rep", "office_bearer", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Batch representative or committee role required",
        )
    return user


def require_office_bearer(
    user: AuthenticatedUser = Depends(require_approved_member),
) -> AuthenticatedUser:
    assert user.profile is not None
    if user.profile.role not in ("office_bearer", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Office bearer or super admin role required",
        )
    return user


def require_super_admin(
    user: AuthenticatedUser = Depends(require_approved_member),
) -> AuthenticatedUser:
    assert user.profile is not None
    if user.profile.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin role required",
        )
    return user
