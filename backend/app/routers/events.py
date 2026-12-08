"""Events and their guest lists: organiser-only management (FR-2..FR-4, FR-7, FR-8).

Every route but the direct guest-intake one requires a valid session
(`current_organiser`, app/routers/__init__.py) and only ever reaches the signed-in
organiser's own events (AC-011): an event that exists but is owned by someone else is
refused exactly like one that does not exist at all, so a caller can never tell the two
apart. No billing, payment or ticket feature exists anywhere here (AC-067).
"""

import csv
import io
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.database import get_db
from app.models import Event, Rsvp, User
from app.routers import current_organiser
from app.schemas_events import (
    CloseEventRequest,
    EventCreate,
    EventRead,
    EventUpdate,
    RsvpCreate,
    RsvpRead,
)

router = APIRouter(prefix="/events", tags=["Events"])

_EVENT_NOT_FOUND = "Event not found."


def _as_aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _event_read(event: Event) -> EventRead:
    return EventRead(
        id=event.id,
        title=event.title,
        description=event.description,
        location=event.location,
        start=event.start_at,
        timezone=event.timezone,
        capacity=event.capacity,
        rsvps_closed=event.rsvps_closed,
        link_token=event.id,
    )


def _rsvp_read(rsvp: Rsvp) -> RsvpRead:
    return RsvpRead(
        id=rsvp.id,
        name=rsvp.name,
        email=rsvp.email,
        response=rsvp.response,
        extra_guests=rsvp.extra_guests,
        answered_at=rsvp.answered_at,
    )


def owned_event(db: DbSession, organiser: User, event_id: str) -> Event:
    """The organiser's own event, or a 404 (AC-011): never reveals that it belongs to
    someone else.
    """
    event = db.get(Event, event_id)
    if event is None or event.organiser_id != organiser.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _EVENT_NOT_FOUND)
    return event


def record_rsvp(db: DbSession, event: Event, body: RsvpCreate) -> Rsvp:
    """Records `body` as a guest's answer to `event` (FR-5..FR-7): updates the guest's
    earlier answer in place when the same email answers again (FR-6), zeroes extra
    guests for anything but Yes, and refuses a Yes that would push the headcount past
    capacity, or any answer once RSVPs are closed.
    """
    if event.rsvps_closed:
        raise HTTPException(status.HTTP_410_GONE, "RSVPs are closed for this event.")

    existing = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.email == body.email)
    ).first()
    extra_guests = body.extra_guests if body.response == "Yes" else 0

    if body.response == "Yes" and event.capacity is not None:
        others = db.scalars(
            select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.response == "Yes")
        ).all()
        if existing is not None:
            others = [r for r in others if r.id != existing.id]
        headcount = sum(1 + r.extra_guests for r in others) + 1 + extra_guests
        if headcount > event.capacity:
            raise HTTPException(status.HTTP_409_CONFLICT, "This event is full.")

    now = datetime.now(UTC)
    if existing is not None:
        existing.name = body.name
        existing.response = body.response
        existing.extra_guests = extra_guests
        existing.answered_at = now
        rsvp = existing
    else:
        rsvp = Rsvp(
            id=str(uuid4()),
            event_id=event.id,
            name=body.name,
            email=body.email,
            response=body.response,
            extra_guests=extra_guests,
            answered_at=now,
        )
        db.add(rsvp)
    db.commit()
    return rsvp


@router.get("")
def list_events(
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[EventRead]:
    """The signed-in organiser's own events, upcoming first then past (AC-011)."""
    events = db.scalars(
        select(Event).where(Event.organiser_id == organiser.id).order_by(Event.start_at)
    ).all()
    return [_event_read(event) for event in events]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreate,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    event = Event(
        id=str(uuid4()),
        organiser_id=organiser.id,
        title=body.title,
        description=body.description,
        location=body.location,
        start_at=_as_aware(body.start),
        timezone=body.timezone,
        capacity=body.capacity,
        rsvps_closed=False,
        created_at=datetime.now(UTC),
    )
    db.add(event)
    db.commit()
    return _event_read(event)


@router.get("/{event_id}")
def get_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    return _event_read(owned_event(db, organiser, event_id))


@router.put("/{event_id}")
def update_event(
    event_id: str,
    body: EventUpdate,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    event = owned_event(db, organiser, event_id)
    if body.title is not None:
        event.title = body.title
    if body.description is not None:
        event.description = body.description
    if body.location is not None:
        event.location = body.location
    if body.start is not None:
        event.start_at = _as_aware(body.start)
    if body.timezone is not None:
        event.timezone = body.timezone
    if body.capacity is not None:
        event.capacity = body.capacity
    db.commit()
    return _event_read(event)


@router.delete("/{event_id}")
def delete_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> dict[str, str]:
    event = owned_event(db, organiser, event_id)
    db.delete(event)
    db.commit()
    return {"detail": "Event deleted."}


@router.post("/{event_id}/close")
def close_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
    body: CloseEventRequest | None = None,
) -> EventRead:
    event = owned_event(db, organiser, event_id)
    event.rsvps_closed = body.rsvps_closed if body is not None else True
    db.commit()
    return _event_read(event)


@router.get("/{event_id}/rsvps")
def list_rsvps(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[RsvpRead]:
    event = owned_event(db, organiser, event_id)
    rsvps = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id).order_by(Rsvp.answered_at)
    ).all()
    return [_rsvp_read(rsvp) for rsvp in rsvps]


@router.get("/{event_id}/rsvps.csv")
def download_rsvps_csv(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    event = owned_event(db, organiser, event_id)
    rsvps = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id).order_by(Rsvp.answered_at)
    ).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["name", "email", "response", "extra_guests", "answered_at"])
    for rsvp in rsvps:
        writer.writerow(
            [rsvp.name, rsvp.email, rsvp.response, rsvp.extra_guests, rsvp.answered_at.isoformat()]
        )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{event.id}-rsvps.csv"'},
    )


@router.post("/{event_id}/rsvps", status_code=status.HTTP_201_CREATED)
def submit_rsvp_directly(
    event_id: str,
    body: RsvpCreate,
    db: Annotated[DbSession, Depends(get_db)],
) -> RsvpRead:
    """Records an RSVP by the real event id, with no session (FR-5): what a guest's
    public link ultimately does, reachable directly without going through the link.
    """
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, _EVENT_NOT_FOUND)
    return _rsvp_read(record_rsvp(db, event, body))
