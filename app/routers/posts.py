from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, require_office_bearer
from app.db import InMemoryAlumniStore, get_store
from app.models import PostCreateRequest, PostResponse

router = APIRouter(tags=["posts"])


@router.get("/api/posts", response_model=list[PostResponse])
def list_published_posts(store: InMemoryAlumniStore = Depends(get_store)) -> list[PostResponse]:
    return store.list_posts(include_unpublished=False)


@router.post(
    "/api/admin/posts",
    response_model=PostResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_post(
    payload: PostCreateRequest,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> PostResponse:
    return store.create_post(actor_id=user.user_id, payload=payload)


@router.delete("/api/admin/posts/{post_id}", status_code=status.HTTP_200_OK)
def delete_post(
    post_id: str,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> dict[str, str]:
    if not store.delete_post(actor_id=user.user_id, post_id=post_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return {"status": "deleted"}
