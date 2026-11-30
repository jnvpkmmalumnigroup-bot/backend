from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

AppRole = Literal["member", "batch_rep", "office_bearer", "super_admin"]
ProfileStatus = Literal["pending", "approved", "rejected"]
HouseName = Literal["Aravali", "Nilgiri", "Shivalik", "Udaygiri"]


class VisibilitySettings(BaseModel):
    show_phone: bool = False
    show_email: bool = False
    show_address: bool = False
    show_company: bool = True
    show_city: bool = True
    show_bio: bool = True


class ProfileUpsertRequest(BaseModel):
    """Schema for member self-service profile creation/updates.
    Intentionally forbids extra fields so clients cannot pass role or status.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=2, max_length=120)
    email: str | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=300)
    batch_year: int = Field(..., ge=1991, le=2026)
    house: HouseName | None = None
    admission_no: str | None = Field(default=None, max_length=50)
    city: str | None = Field(default=None, max_length=100)
    country: str = Field(default="India", max_length=100)
    profession: str | None = Field(default=None, max_length=120)
    company: str | None = Field(default=None, max_length=120)
    bio: str | None = Field(default=None, max_length=1000)
    photo_url: str | None = None
    visibility: VisibilitySettings = Field(default_factory=VisibilitySettings)
    consent_accepted: bool = False


class ProfileResponse(BaseModel):
    id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    batch_year: int
    house: HouseName | None = None
    admission_no: str | None = None
    city: str | None = None
    country: str = "India"
    profession: str | None = None
    company: str | None = None
    bio: str | None = None
    photo_url: str | None = None
    visibility: VisibilitySettings = Field(default_factory=VisibilitySettings)
    role: AppRole = "member"
    status: ProfileStatus = "pending"
    consent_accepted_at: datetime | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    assigned_batches: list[int] = Field(default_factory=list)


class DirectoryProfile(BaseModel):
    """Privacy-masked directory entry. Never includes admission_no."""

    id: str
    full_name: str
    batch_year: int
    house: HouseName | None = None
    city: str | None = None
    country: str = "India"
    profession: str | None = None
    company: str | None = None
    bio: str | None = None
    photo_url: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    role: AppRole = "member"


class DirectoryResponse(BaseModel):
    items: list[DirectoryProfile]
    total: int
    page: int
    page_size: int


class ApprovalDecisionRequest(BaseModel):
    status: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=300)


class EventCreateRequest(BaseModel):
    id: str | None = None
    title: str = Field(..., min_length=3, max_length=160)
    category: str = Field(default="Flagship Meet", max_length=60)
    event_date: datetime
    date_label: str | None = None
    time_label: str | None = None
    venue: str = Field(..., min_length=2, max_length=160)
    organising_batch: int | None = Field(default=None, ge=1991, le=2026)
    rsvp_deadline: datetime | None = None
    description: str | None = None
    image_url: str | None = None
    featured: bool = False


class EventResponse(BaseModel):
    id: str
    title: str
    category: str
    event_date: datetime
    date_label: str | None = None
    time_label: str | None = None
    venue: str
    organising_batch: int | None = None
    rsvp_deadline: datetime | None = None
    description: str | None = None
    image_url: str | None = None
    featured: bool = False
    rsvp_count: int = 0


class RsvpRequest(BaseModel):
    guest_count: int = Field(default=0, ge=0, le=10)
    notes: str | None = Field(default=None, max_length=300)


class RsvpResponse(BaseModel):
    id: str
    event_id: str
    profile_id: str
    guest_count: int
    notes: str | None = None


class PostCreateRequest(BaseModel):
    slug: str | None = None
    title: str = Field(..., min_length=3, max_length=180)
    summary: str | None = Field(default=None, max_length=320)
    body_markdown: str = Field(..., min_length=5)
    pinned: bool = False
    published: bool = True


class PostResponse(BaseModel):
    id: str
    slug: str
    title: str
    summary: str | None = None
    body_markdown: str
    pinned: bool = False
    published: bool = True
    author_id: str | None = None
    published_at: datetime


class GalleryCreateRequest(BaseModel):
    event_id: str | None = None
    title: str = Field(..., min_length=3, max_length=160)
    description: str | None = Field(default=None, max_length=400)
    album_url: str = Field(..., min_length=8, max_length=500)
    cover_image_url: str | None = None
    batch_year: int | None = Field(default=None, ge=1991, le=2026)


class GalleryResponse(BaseModel):
    id: str
    event_id: str | None = None
    title: str
    description: str | None = None
    album_url: str
    cover_image_url: str | None = None
    batch_year: int | None = None
    created_at: datetime


class ContactMessageRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    batch_year: str | None = Field(default=None, max_length=40)
    email: EmailStr
    message: str = Field(..., min_length=5, max_length=2000)


class ContactMessageResponse(BaseModel):
    id: str
    full_name: str
    batch_year: str | None = None
    email: str
    message: str
    created_at: datetime


class AuditLogEntry(BaseModel):
    id: str
    actor_id: str | None = None
    action: str
    target_type: str
    target_id: str
    metadata: dict[str, object] = Field(default_factory=dict)
    created_at: datetime


class RoleUpdateRequest(BaseModel):
    role: AppRole
    assigned_batches: list[int] | None = None
