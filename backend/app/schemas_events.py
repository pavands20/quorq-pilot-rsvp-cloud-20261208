"""Pydantic request and response models for events and RSVPs (FR-2..FR-8).

Kept apart from app/schemas.py (generated from the approved API spec and not writable
by the defect fixer) so the events feature can be added without touching it. Every
model is an ApiModel, so its JSON uses camelCase names (app/api_model.py): `start`
stays `start`, but `extra_guests` becomes `extraGuests` and so on.
"""

from datetime import datetime

from app.api_model import ApiModel


class EventCreate(ApiModel):
    """POST /events body. `location` is optional: a title, a start and a timezone are
    enough to create an event; it can be filled in later with PUT.
    """

    title: str
    description: str | None = None
    location: str | None = None
    start: datetime
    timezone: str
    capacity: int | None = None


class EventUpdate(ApiModel):
    """PUT /events/{id} body. Every field is optional: only the fields present are
    changed, everything else keeps its prior value.
    """

    title: str | None = None
    description: str | None = None
    location: str | None = None
    start: datetime | None = None
    timezone: str | None = None
    capacity: int | None = None


class EventRead(ApiModel):
    """An event as the organiser (or, for `link_token`, a guest) sees it. No billing,
    payment, ticket, recurring, multi-organiser or calendar field exists here (AC-067,
    AC-068). `link_token` is simply the event's own id (app/models.py: `Event`).
    """

    id: str
    title: str
    description: str | None = None
    location: str | None = None
    start: datetime
    timezone: str
    capacity: int | None = None
    rsvps_closed: bool = False
    link_token: str | None = None


class CloseEventRequest(ApiModel):
    """POST /events/{id}/close body. Optional: no body at all means "close"."""

    rsvps_closed: bool = True


class RsvpCreate(ApiModel):
    """POST .../rsvps and POST /public/events/{link_token}/rsvp body."""

    name: str
    email: str
    response: str
    extra_guests: int = 0


class RsvpRead(ApiModel):
    """A guest's answer, as the organiser's guest list shows it."""

    id: str
    name: str
    email: str
    response: str
    extra_guests: int = 0
    answered_at: datetime


class PublicEventRead(ApiModel):
    """GET /public/events/{link_token}: what a guest sees. No names, emails or
    headcount (US-005): just enough to decide whether to answer.
    """

    title: str
    start: datetime
    timezone: str
    location: str | None = None
    description: str | None = None
    rsvp_open: bool = True
