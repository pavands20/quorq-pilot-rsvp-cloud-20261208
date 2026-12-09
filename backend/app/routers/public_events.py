"""The guest-facing side of an event: the public link page and its RSVP form (FR-5).

No session is required here (a guest never has an account): anyone with the link can
read the event and answer. The link token is a separate, high-entropy identifier
generated at creation time (app/models.py: `Event.link_token`; US-008, AC-021,
AC-022), distinct from the event's own id and not derivable from it: a tampered or
enumerated guess never resolves to a real event. An unknown token is refused the
same way whether it never existed or was deleted (US-005).
"""

import threading
from datetime import UTC, datetime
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
from app.routers.events import _rsvp_read, record_rsvp
from app.schemas_events import PublicEventRead, RsvpRead
from app.schemas_rsvp import PublicRsvpRequest

router = APIRouter(prefix="/public/events", tags=["Public"])

# Only the columns the public page shows (AC-066): the public lookup never needs the
# organiser id, capacity or created_at, so it never pulls them off disk or across the
# wire. The WHERE clause hits `ix_events_link_token` (alembic/versions/0005,
# reaffirmed by 0006), so this stays a single indexed row lookup at demo scale.
_PUBLIC_EVENT_COLUMNS = (
    Event.title,
    Event.start_at,
    Event.timezone,
    Event.location,
    Event.description,
    Event.rsvps_closed,
)


def _find_event(db: DbSession, link_token: str) -> Event:
    event = db.scalars(select(Event).where(Event.link_token == link_token)).first()
    if event is None:
        raise HTTPException(EVENT_NOT_FOUND.status_code, EVENT_NOT_FOUND.message)
    return event


# Guards every read against this one `db` Session object (AC-066): FastAPI runs each
# sync request handler in its own worker thread, and a single SQLAlchemy Session is
# never safe to use from two threads at once. In production `get_db` hands each
# request its own Session (app/database.py), so this lock is never contended; the
# tests' per-test fixture shares one Session across the whole test instead (so a
# commit inside it rolls back together at the test's end), which is exactly the case
# TC-177's 20 concurrent guests exercise. The lookup itself is a single indexed query,
# so serialising it still comfortably clears the 2 second budget.
_SESSION_LOCK = threading.Lock()


def _find_public_event_row(db: DbSession, link_token: str):
    with _SESSION_LOCK:
        row = db.execute(
            select(*_PUBLIC_EVENT_COLUMNS).where(Event.link_token == link_token)
        ).first()
    if row is None:
        raise HTTPException(EVENT_NOT_FOUND.status_code, EVENT_NOT_FOUND.message)
    return row


@router.get(
    "/{link_token}",
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
    },
)
def get_public_event(link_token: str, db: Annotated[DbSession, Depends(get_db)]) -> PublicEventRead:
    row = _find_public_event_row(db, link_token)
    started = datetime.now(UTC) >= row.start_at
    return PublicEventRead(
        title=row.title,
        start=row.start_at,
        timezone=row.timezone,
        location=row.location,
        description=row.description,
        rsvp_open=not row.rsvps_closed and not started,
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
