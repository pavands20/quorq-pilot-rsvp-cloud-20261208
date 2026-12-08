"""The guest-facing side of an event: the public link page and its RSVP form (FR-5).

No session is required here (a guest never has an account): anyone with the link can
read the event and answer. The link token is a separate, high-entropy identifier
generated at creation time (app/models.py: `Event.link_token`; US-008, AC-021,
AC-022), distinct from the event's own id and not derivable from it: a tampered or
enumerated guess never resolves to a real event. An unknown token is refused the
same way whether it never existed or was deleted (US-005).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.database import get_db
from app.errors import (
    EVENT_FULL,
    EVENT_NOT_FOUND,
    EVENT_RSVP_CLOSED_STARTED,
    RSVP_EXTRA_GUESTS_RANGE,
    RSVP_INVALID_EMAIL,
    RSVP_NAME_REQUIRED,
)
from app.models import Event
from app.routers.events import _event_started, _rsvp_read, record_rsvp
from app.schemas_events import PublicEventRead, RsvpRead
from app.schemas_rsvp import PublicRsvpRequest

router = APIRouter(prefix="/public/events", tags=["Public"])


def _find_event(db: DbSession, link_token: str) -> Event:
    event = db.scalars(select(Event).where(Event.link_token == link_token)).first()
    if event is None:
        raise HTTPException(EVENT_NOT_FOUND.status_code, EVENT_NOT_FOUND.message)
    return event


@router.get(
    "/{link_token}",
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
    },
)
def get_public_event(link_token: str, db: Annotated[DbSession, Depends(get_db)]) -> PublicEventRead:
    event = _find_event(db, link_token)
    return PublicEventRead(
        title=event.title,
        start=event.start_at,
        timezone=event.timezone,
        location=event.location,
        description=event.description,
        rsvp_open=not event.rsvps_closed and not _event_started(event),
    )


@router.post(
    "/{link_token}/rsvp",
    status_code=status.HTTP_201_CREATED,
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
        EVENT_RSVP_CLOSED_STARTED.status_code: {
            "description": EVENT_RSVP_CLOSED_STARTED.message,
        },
        RSVP_NAME_REQUIRED.status_code: {
            "description": (
                f"{RSVP_NAME_REQUIRED.message} / {RSVP_INVALID_EMAIL.message} / "
                f"{RSVP_EXTRA_GUESTS_RANGE.message}"
            ),
        },
        EVENT_FULL.status_code: {"description": EVENT_FULL.message},
    },
)
def submit_public_rsvp(
    link_token: str,
    body: PublicRsvpRequest,
    db: Annotated[DbSession, Depends(get_db)],
) -> RsvpRead:
    event = _find_event(db, link_token)
    return _rsvp_read(record_rsvp(db, event, body))
