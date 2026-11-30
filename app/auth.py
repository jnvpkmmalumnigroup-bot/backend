from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import httpx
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


@lru_cache(maxsize=4)
def _get_jwks_client(supabase_url: str) -> jwt.PyJWKClient:
    jwks_url = f"{supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
    return jwt.PyJWKClient(jwks_url, cache_keys=True)


def _verify_via_supabase_auth_api(token: str) -> dict[str, object] | None:
    """Fallback token check against Supabase Auth /auth/v1/user (handles ES256/key rotation)."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        return None
    if "your-project" in settings.supabase_url:
        return None
    try:
        resp = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={
                "apikey": settings.supabase_anon_key,
                "Authorization": f"Bearer {token}",
            },
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            user_id = data.get("id")
            if isinstance(user_id, str) and user_id:
                return {"sub": user_id, "email": data.get("email")}
    except httpx.HTTPError:
        return None
    return None


def decode_supabase_jwt(token: str) -> dict[str, object]:
    settings = get_settings()
    payload: dict[str, object] | None = None

    try:
        header = jwt.get_unverified_header(token)
        alg = str(header.get("alg", "HS256"))
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc

    if alg == "HS256":
        try:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
        except jwt.PyJWTError:
            payload = None
    elif settings.supabase_url and "your-project" not in settings.supabase_url:
        try:
            signing_key = _get_jwks_client(settings.supabase_url).get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                options={"verify_aud": False},
            )
        except Exception:
            payload = None

    if payload is None:
        payload = _verify_via_supabase_auth_api(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )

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
