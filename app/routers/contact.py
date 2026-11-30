from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.auth import AuthenticatedUser, require_office_bearer
from app.db import InMemoryAlumniStore, get_store
from app.models import ContactMessageRequest, ContactMessageResponse

router = APIRouter(tags=["contact"])


@router.post(
    "/api/contact",
    response_model=ContactMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_contact_message(
    payload: ContactMessageRequest,
    store: InMemoryAlumniStore = Depends(get_store),
) -> ContactMessageResponse:
    return store.create_contact_message(payload)


@router.get("/api/admin/contact", response_model=list[ContactMessageResponse])
def list_contact_messages(
    _user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> list[ContactMessageResponse]:
    return store.list_contact_messages()
