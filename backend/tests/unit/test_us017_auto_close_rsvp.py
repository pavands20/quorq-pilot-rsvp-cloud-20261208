"""Unit tests for automatic RSVP closing once an event has started (US-017, AC-048,
AC-049). `Event.rsvps_closed` stays `False` throughout: these tests verify the
behaviour kicks in purely from a past `start_at`, regardless of the organiser ever
closing RSVPs explicitly.
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_RSVP_CLOSED_STARTED
from app.models import Event
from app.routers.events import record_rsvp
from app.routers.public_events import get_public_event
from app.schemas_rsvp import PublicRsvpRequest

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_PAST = datetime.now(UTC) - timedelta(days=1)


def _organiser(db_session: Session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _event(db_session: Session, **overrides: object) -> Event:
    organiser = _organiser(db_session)
    data: dict[str, object] = {
        "id": str(uuid4()),
        "organiser_id": organiser.id,
        "title": "Team Standup",
        "description": None,
        "location": "Office",
        "start_at": _FUTURE,
        "timezone": "Europe/London",
        "capacity": None,
        "rsvps_closed": False,
        "link_token": secrets.token_hex(16),
        "created_at": datetime.now(UTC),
    }
    data.update(overrides)
    event = Event(**data)
    db_session.add(event)
    db_session.commit()
    return event


def test_ac048_public_page_shows_closed_once_start_time_has_passed(db_session: Session) -> None:
    event = _event(db_session, start_at=_PAST)
    public = get_public_event(event.link_token, db_session)
    assert public.rsvp_open is False


def test_ac048_public_page_shows_open_before_start_time(db_session: Session) -> None:
    event = _event(db_session, start_at=_FUTURE)
    public = get_public_event(event.link_token, db_session)
    assert public.rsvp_open is True


def test_ac049_new_rsvp_is_refused_once_start_time_has_passed(db_session: Session) -> None:
    event = _event(db_session, start_at=_PAST)
    body = PublicRsvpRequest(
        name="Rahul Singh", email="rahul@example.com", response="Yes", extra_guests=1
    )
    with pytest.raises(HTTPException) as exc:
        record_rsvp(db_session, event, body)
    assert exc.value.status_code == EVENT_RSVP_CLOSED_STARTED.status_code
    assert exc.value.detail == EVENT_RSVP_CLOSED_STARTED.message


def test_ac049_updating_an_existing_rsvp_is_refused_once_start_time_has_passed(
    db_session: Session,
) -> None:
    event = _event(db_session, start_at=_FUTURE)
    original = PublicRsvpRequest(
        name="Priya Nair", email="priya@example.com", response="Yes", extra_guests=2
    )
    record_rsvp(db_session, event, original)

    event.start_at = _PAST
    db_session.commit()

    update = PublicRsvpRequest(
        name="Priya Nair", email="priya@example.com", response="No", extra_guests=0
    )
    with pytest.raises(HTTPException) as exc:
        record_rsvp(db_session, event, update)
    assert exc.value.status_code == EVENT_RSVP_CLOSED_STARTED.status_code
    assert exc.value.detail == EVENT_RSVP_CLOSED_STARTED.message
