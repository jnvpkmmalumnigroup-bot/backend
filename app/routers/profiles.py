from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import InMemoryAlumniStore, get_store
from app.models import ProfileResponse, ProfileUpsertRequest

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.get("/me", response_model=ProfileResponse)
def get_my_profile(
    user: AuthenticatedUser = Depends(get_current_user),
) -> ProfileResponse:
    if user.profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not completed yet",
        )
    return user.profile


@router.put("/me", response_model=ProfileResponse)
def upsert_my_profile(
    payload: ProfileUpsertRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    store: InMemoryAlumniStore = Depends(get_store),
) -> ProfileResponse:
    try:
        return store.upsert_profile(user.user_id, user.email, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.delete("/me", status_code=status.HTTP_200_OK)
def delete_my_account(
    user: AuthenticatedUser = Depends(get_current_user),
    store: InMemoryAlumniStore = Depends(get_store),
) -> dict[str, str]:
    deleted = store.delete_profile(user.user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )
    return {"status": "deleted", "message": "Your profile and RSVPs have been permanently erased."}
