from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, require_batch_rep_or_above
from app.db import InMemoryAlumniStore, get_store
from app.models import ApprovalDecisionRequest, ProfileResponse

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.get("/pending", response_model=list[ProfileResponse])
def list_pending_approvals(
    user: AuthenticatedUser = Depends(require_batch_rep_or_above),
    store: InMemoryAlumniStore = Depends(get_store),
) -> list[ProfileResponse]:
    assert user.profile is not None
    if user.profile.role in ("office_bearer", "super_admin"):
        return store.list_pending_approvals(allowed_batches=None)

    assigned_batches = store.get_assigned_batches(user.user_id)
    return store.list_pending_approvals(allowed_batches=assigned_batches)


@router.post("/{profile_id}", response_model=ProfileResponse)
def decide_profile_approval(
    profile_id: str,
    payload: ApprovalDecisionRequest,
    user: AuthenticatedUser = Depends(require_batch_rep_or_above),
    store: InMemoryAlumniStore = Depends(get_store),
) -> ProfileResponse:
    assert user.profile is not None
    target = store.get_profile(profile_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending profile not found",
        )
    if target.id == user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve or reject your own profile",
        )

    if user.profile.role == "batch_rep":
        assigned_batches = store.get_assigned_batches(user.user_id)
        if target.batch_year not in assigned_batches:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Batch representatives can only review profiles from their own assigned batch",
            )

    return store.decide_approval(
        profile_id=profile_id,
        actor_id=user.user_id,
        new_status=payload.status,
        reason=payload.reason,
    )
