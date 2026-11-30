from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, require_office_bearer, require_super_admin
from app.db import InMemoryAlumniStore, get_store
from app.models import AuditLogEntry, ProfileResponse, RoleUpdateRequest

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/audit-logs", response_model=list[AuditLogEntry])
def get_audit_logs(
    _user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> list[AuditLogEntry]:
    return store.list_audit_logs()


@router.put("/users/{profile_id}/role", response_model=ProfileResponse)
def update_user_role(
    profile_id: str,
    payload: RoleUpdateRequest,
    user: AuthenticatedUser = Depends(require_super_admin),
    store: InMemoryAlumniStore = Depends(get_store),
) -> ProfileResponse:
    try:
        return store.update_role(
            profile_id=profile_id,
            actor_id=user.user_id,
            role=payload.role,
            assigned_batches=payload.assigned_batches,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found"
        ) from exc
