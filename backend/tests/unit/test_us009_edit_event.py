"""Unit tests for PUT /events/{id} (US-009.1, AC-023..AC-025)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import (
    EVENT_CAPACITY_INVALID,
    EVENT_DESCRIPTION_TOO_LONG,
    EVENT_START_NOT_FUTURE,
    EVENT_TITLE_REQUIRED,
)
from app.models import Event
from app.routers.events import get_event, owned_event, update_event
from app.schemas_events import EventUpdate

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_LATER = datetime.now(UTC) + timedelta(days=60)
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
        "title": "Autumn Meetup",
        "description": "Networking event for local professionals",
        "location": "Community Hall, Pune",
        "start_at": _FUTURE,
        "timezone": "Asia/Kolkata",
        "capacity": 50,
        "rsvps_closed": False,
        "link_token": secrets.token_hex(16),
        "created_at": datetime.now(UTC),
    }
    data.update(overrides)
    event = Event(**data)
    db_session.add(event)
    db_session.commit()
    return event, organiser


def test_ac023_a_fully_valid_edit_changes_every_field(db_session: Session) -> None:
    event, organiser = _event(db_session)
    body = EventUpdate(
        title="Autumn Meetup Rescheduled",
        start=_LATER.replace(tzinfo=None),
        timezone="Asia/Kolkata",
        location="Grand Hall, Pune",
        description="Updated networking event details",
        capacity=80,
    )
    result = update_event(event.id, body, organiser, db_session)
    assert result.title == "Autumn Meetup Rescheduled"
    assert result.location == "Grand Hall, Pune"
    assert result.description == "Updated networking event details"
    assert result.capacity == 80
    assert event.title == "Autumn Meetup Rescheduled"
    assert event.capacity == 80


def test_ac023_an_edit_is_visible_through_get_event(db_session: Session) -> None:
    event, organiser = _event(db_session)
    update_event(event.id, EventUpdate(title="New Title"), organiser, db_session)
    result = get_event(event.id, organiser, db_session)
    assert result.title == "New Title"


def test_ac024_rejects_an_empty_title_and_keeps_the_prior_value(db_session: Session) -> None:
    event, organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        update_event(event.id, EventUpdate(title=""), organiser, db_session)
    assert exc.value.status_code == EVENT_TITLE_REQUIRED.status_code
    assert exc.value.detail == EVENT_TITLE_REQUIRED.message
    assert event.title == "Autumn Meetup"


def test_ac024_rejects_a_start_time_not_in_the_future_and_keeps_the_prior_value(
    db_session: Session,
) -> None:
    event, organiser = _event(db_session)
    before = event.start_at
    with pytest.raises(HTTPException) as exc:
        update_event(
            event.id,
            EventUpdate(start=_PAST.replace(tzinfo=None)),
            organiser,
            db_session,
        )
    assert exc.value.status_code == EVENT_START_NOT_FUTURE.status_code
    assert event.start_at == before


@pytest.mark.parametrize("capacity", [0, 1001])
def test_ac024_rejects_an_out_of_range_capacity_and_keeps_the_prior_value(
    db_session: Session, capacity: int
) -> None:
    event, organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        update_event(event.id, EventUpdate(capacity=capacity), organiser, db_session)
    assert exc.value.status_code == EVENT_CAPACITY_INVALID.status_code
    assert event.capacity == 50


def test_ac024_rejects_a_description_over_its_limit_and_keeps_the_prior_value(
    db_session: Session,
) -> None:
    event, organiser = _event(db_session)
    before = event.description
    with pytest.raises(HTTPException) as exc:
        update_event(
            event.id,
            EventUpdate(description="D" * 2001),
            organiser,
            db_session,
        )
    assert exc.value.status_code == EVENT_DESCRIPTION_TOO_LONG.status_code
    assert event.description == before


def test_ac025_viewing_another_organisers_event_is_refused(db_session: Session) -> None:
    owner_event, _owner = _event(db_session)
    _other_event, other_organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        owned_event(db_session, other_organiser, owner_event.id)
    assert exc.value.status_code == 404


def test_ac025_editing_another_organisers_event_is_refused_and_keeps_its_values(
    db_session: Session,
) -> None:
    owner_event, _owner = _event(db_session, title="Diego's Workshop")
    _other_event, other_organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        update_event(
            owner_event.id,
            EventUpdate(title="Hacked Title"),
            other_organiser,
            db_session,
        )
    assert exc.value.status_code == 404
    assert owner_event.title == "Diego's Workshop"
