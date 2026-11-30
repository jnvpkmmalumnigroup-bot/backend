from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import (
    AuthenticatedUser,
    require_approved_member,
    require_office_bearer,
)
from app.db import InMemoryAlumniStore, get_store
from app.models import EventCreateRequest, EventResponse, RsvpRequest, RsvpResponse
from app.services.email import EmailService, get_email_service

router = APIRouter(tags=["events"])


@router.get("/api/events", response_model=list[EventResponse])
def list_events(store: InMemoryAlumniStore = Depends(get_store)) -> list[EventResponse]:
    return store.list_events()


@router.get("/api/events/my-rsvps", response_model=list[RsvpResponse])
def get_my_rsvps(
    user: AuthenticatedUser = Depends(require_approved_member),
    store: InMemoryAlumniStore = Depends(get_store),
) -> list[RsvpResponse]:
    return store.list_user_rsvps(user.user_id)


@router.post("/api/events/{event_id}/rsvp", response_model=RsvpResponse)
async def rsvp_to_event(
    event_id: str,
    payload: RsvpRequest,
    user: AuthenticatedUser = Depends(require_approved_member),
    store: InMemoryAlumniStore = Depends(get_store),
    email_service: EmailService = Depends(get_email_service),
) -> RsvpResponse:
    assert user.profile is not None
    event = store.get_event(event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    try:
        rsvp = store.upsert_rsvp(event_id=event_id, profile_id=user.user_id, payload=payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    await email_service.send_rsvp_confirmation(
        to_email=user.profile.email or user.email,
        member_name=user.profile.full_name,
        event_title=event.title,
        venue=event.venue,
        guest_count=payload.guest_count,
    )
    return rsvp


@router.delete("/api/events/{event_id}/rsvp", status_code=status.HTTP_200_OK)
def cancel_rsvp(
    event_id: str,
    user: AuthenticatedUser = Depends(require_approved_member),
    store: InMemoryAlumniStore = Depends(get_store),
) -> dict[str, str]:
    removed = store.delete_rsvp(event_id=event_id, profile_id=user.user_id)
    if not removed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RSVP not found")
    return {"status": "cancelled"}


@router.post(
    "/api/admin/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    payload: EventCreateRequest,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> EventResponse:
    return store.create_event(actor_id=user.user_id, payload=payload)


@router.put("/api/admin/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: str,
    payload: EventCreateRequest,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> EventResponse:
    try:
        return store.update_event(actor_id=user.user_id, event_id=event_id, payload=payload)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found"
        ) from exc


@router.delete("/api/admin/events/{event_id}", status_code=status.HTTP_200_OK)
def delete_event(
    event_id: str,
    user: AuthenticatedUser = Depends(require_office_bearer),
    store: InMemoryAlumniStore = Depends(get_store),
) -> dict[str, str]:
    if not store.delete_event(actor_id=user.user_id, event_id=event_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return {"status": "deleted"}
