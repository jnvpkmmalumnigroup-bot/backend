from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, require_office_bearer
from app.db import InMemoryAlumniStore, get_store
from app.models import GalleryCreateRequest, GalleryResponse

router = APIRouter(tags=["galleries"])


@router.get("/api/galleries", response_model=list[GalleryResponse])
def list_galleries(store: InMemoryAlumniStore = Depends(get_store)) -> list[GalleryResponse]:
    return store.list_galleries()


@router.post(
    "/api/admin/galleries",
    response_model=GalleryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_gallery(
    payload: GalleryCreateRequest,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> GalleryResponse:
    return store.create_gallery(actor_id=user.user_id, payload=payload)


@router.delete("/api/admin/galleries/{gallery_id}", status_code=status.HTTP_200_OK)
def delete_gallery(
    gallery_id: str,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> dict[str, str]:
    if not store.delete_gallery(actor_id=user.user_id, gallery_id=gallery_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gallery not found")
    return {"status": "deleted"}
