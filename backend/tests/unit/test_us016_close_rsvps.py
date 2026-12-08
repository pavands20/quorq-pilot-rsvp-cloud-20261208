"""Unit tests for POST /events/{id}/close (US-016.1, AC-046, AC-047)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_CANNOT_REOPEN_STARTED
from app.models import Event
from app.routers.events import close_event
from app.routers.public_events import get_public_event
from app.schemas_events import CloseEventRequest

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_PAST = datetime.now(UTC) - timedelta(days=1)


def _organiser(db_session: Session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _event(db_session: Session, organiser=None, **overrides: object) -> tuple[Event, object]:
    organiser = organiser or _organiser(db_session)
    data: dict[str, object] = {
        "id": str(uuid4()),
        "organiser_id": organiser.id,
        "title": "Spring Meetup",
        "description": None,
        "location": "Community Hall",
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
    return event, organiser


def test_ac046_closing_rsvps_sets_the_flag_and_is_reported_in_the_response(
    db_session: Session,
) -> None:
    event, organiser = _event(db_session, rsvps_closed=False)
    result = close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=True))
    assert result.rsvps_closed is True
    assert event.rsvps_closed is True


def test_ac046_closing_with_no_body_at_all_also_closes(db_session: Session) -> None:
    event, organiser = _event(db_session, rsvps_closed=False)
    result = close_event(event.id, organiser, db_session, None)
    assert result.rsvps_closed is True
    assert event.rsvps_closed is True


def test_ac046_closed_rsvps_show_as_closed_on_the_public_page(db_session: Session) -> None:
    event, organiser = _event(db_session, rsvps_closed=False)
    close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=True))
    public = get_public_event(event.link_token, db_session)
    assert public.rsvp_open is False


def test_ac047_reopening_before_start_time_clears_the_flag(db_session: Session) -> None:
    event, organiser = _event(db_session, rsvps_closed=True)
    result = close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=False))
    assert result.rsvps_closed is False
    assert event.rsvps_closed is False


def test_ac047_reopened_rsvps_show_as_open_on_the_public_page(db_session: Session) -> None:
    event, organiser = _event(db_session, rsvps_closed=True)
    close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=False))
    public = get_public_event(event.link_token, db_session)
    assert public.rsvp_open is True


def test_ac047_reopening_is_refused_once_the_start_time_has_passed(db_session: Session) -> None:
    event, organiser = _event(db_session, rsvps_closed=True, start_at=_PAST)
    with pytest.raises(HTTPException) as exc:
        close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=False))
    assert exc.value.status_code == EVENT_CANNOT_REOPEN_STARTED.status_code
    assert exc.value.detail == EVENT_CANNOT_REOPEN_STARTED.message
    assert event.rsvps_closed is True


def test_ac047_another_organisers_event_cannot_be_reopened(db_session: Session) -> None:
    owner_event, _owner = _event(db_session, rsvps_closed=True)
    _other_event, other_organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        close_event(
            owner_event.id, other_organiser, db_session, CloseEventRequest(rsvps_closed=False)
        )
    assert exc.value.status_code == 404
    assert owner_event.rsvps_closed is True
