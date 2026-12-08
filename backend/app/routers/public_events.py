"""The guest-facing side of an event: the public link page and its RSVP form (FR-5).

No session is required here (a guest never has an account): anyone with the link can
read the event and answer. The link token is simply the event's own id
(app/models.py: `Event`); an unknown id is refused the same way whether it never
existed or was deleted (US-005).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session as DbSession

from app.database import get_db
from app.errors import EVENT_RSVP_CLOSED_STARTED
from app.models import Event
from app.routers.events import _rsvp_read, record_rsvp
from app.schemas_events import PublicEventRead, RsvpCreate, RsvpRead

router = APIRouter(prefix="/public/events", tags=["Public"])


def _find_event(db: DbSession, link_token: str) -> Event:
    event = db.get(Event, link_token)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found.")
    return event


@router.get("/{link_token}")
def get_public_event(link_token: str, db: Annotated[DbSession, Depends(get_db)]) -> PublicEventRead:
    event = _find_event(db, link_token)
    return PublicEventRead(
        title=event.title,
        start=event.start_at,
        timezone=event.timezone,
        location=event.location,
        description=event.description,
        rsvp_open=not event.rsvps_closed,
    )


@router.post(
    "/{link_token}/rsvp",
    status_code=status.HTTP_201_CREATED,
    responses={
        EVENT_RSVP_CLOSED_STARTED.status_code: {
            "description": EVENT_RSVP_CLOSED_STARTED.message,
        },
    },
)
def submit_public_rsvp(
    link_token: str,
    body: RsvpCreate,
    db: Annotated[DbSession, Depends(get_db)],
) -> RsvpRead:
    event = _find_event(db, link_token)
    return _rsvp_read(record_rsvp(db, event, body))
