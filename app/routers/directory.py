from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.auth import AuthenticatedUser, require_approved_member
from app.db import InMemoryAlumniStore, get_store
from app.models import DirectoryResponse, HouseName

router = APIRouter(prefix="/api/directory", tags=["directory"])


@router.get("", response_model=DirectoryResponse)
def search_directory(
    batch_year: int | None = Query(default=None, ge=1991, le=2026),
    house: HouseName | None = Query(default=None),
    city: str | None = Query(default=None),
    profession: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: AuthenticatedUser = Depends(require_approved_member),
    store: InMemoryAlumniStore = Depends(get_store),
) -> DirectoryResponse:
    items, total = store.list_directory(
        batch_year=batch_year,
        house=house,
        city=city,
        profession=profession,
        q=q,
        page=page,
        page_size=page_size,
    )
    return DirectoryResponse(items=items, total=total, page=page, page_size=page_size)
