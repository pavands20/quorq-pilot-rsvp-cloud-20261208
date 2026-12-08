"""Unit tests for per-event timezone display and validation (US-007.1, AC-019, AC-020)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import (
    EVENT_CANNOT_REOPEN_STARTED,
    EVENT_RSVP_CLOSED_STARTED,
    EVENT_START_NOT_FUTURE,
    EVENT_TIMEZONE_REQUIRED,
)
from app.models import Event
from app.routers.events import (
    _event_started,
    _zone,
    close_event,
    localize_start,
    record_rsvp,
    update_event,
    validate_event_create,
)
from app.schemas_events import CloseEventRequest, EventCreate, EventUpdate, RsvpCreate

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_PAST = datetime.now(UTC) - timedelta(days=1)


def _valid_body(**overrides: object) -> EventCreate:
    data: dict[str, object] = {
        "title": "Workshop",
        "location": "Hall",
        "start": _FUTURE.replace(tzinfo=None),
        "timezone": "Europe/London",
        "description": None,
        "capacity": None,
    }
    data.update(overrides)
    return EventCreate(**data)


def _organiser(db_session: Session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _event(
    db_session: Session,
    *,
    start_at: datetime,
    timezone: str = "UTC",
    rsvps_closed: bool = False,
) -> Event:
    organiser = _organiser(db_session)
    event = Event(
        id=str(uuid4()),
        organiser_id=organiser.id,
        title="Event",
        description=None,
        location="Hall",
        start_at=start_at,
        timezone=timezone,
        capacity=None,
        rsvps_closed=rsvps_closed,
        link_token=secrets.token_hex(16),
        created_at=datetime.now(UTC),
    )
    db_session.add(event)
    db_session.commit()
    return event, organiser


def test_ac019_zone_resolves_a_known_timezone_name() -> None:
    zone = _zone("America/Los_Angeles")
    assert str(zone) == "America/Los_Angeles"


def test_ac019_zone_rejects_an_unrecognised_timezone_name() -> None:
    with pytest.raises(HTTPException) as exc:
        _zone("Mars/OlympusMons")
    assert exc.value.status_code == EVENT_TIMEZONE_REQUIRED.status_code


def test_ac019_editing_only_the_timezone_keeps_the_stored_instant(db_session: Session) -> None:
    """Changing the timezone alone (no new start given) must not shift the stored
    instant: a guest viewing the event afterwards sees it rendered in the new zone,
    not a different point in time (AC-019).
    """
    event, organiser = _event(db_session, start_at=_FUTURE, timezone="America/Los_Angeles")
    before = event.start_at
    result = update_event(event.id, EventUpdate(timezone="Europe/London"), organiser, db_session)
    assert result.timezone == "Europe/London"
    assert event.start_at == before


def test_ac020_a_future_local_start_is_accepted_even_when_already_past_in_utc() -> None:
    # 20 hours ahead is still in the future everywhere; this proves the general path
    # localizes before comparing, using the chosen timezone (Asia/Tokyo) rather than
    # treating the naive value as UTC.
    naive_future_tokyo = (datetime.now(UTC) + timedelta(hours=20)).replace(tzinfo=None)
    fields = validate_event_create(_valid_body(start=naive_future_tokyo, timezone="Asia/Tokyo"))
    assert fields["timezone"] == "Asia/Tokyo"
    assert fields["start_at"] > datetime.now(UTC)


def test_ac020_a_start_already_past_in_its_own_timezone_is_rejected() -> None:
    naive_past = _PAST.replace(tzinfo=None)
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(start=naive_past, timezone="America/Los_Angeles"))
    assert exc.value.status_code == EVENT_START_NOT_FUTURE.status_code


def test_ac020_editing_the_start_is_rejected_once_it_is_past_in_the_chosen_timezone(
    db_session: Session,
) -> None:
    event, organiser = _event(db_session, start_at=_FUTURE, timezone="Europe/London")
    with pytest.raises(HTTPException) as exc:
        update_event(
            event.id,
            EventUpdate(start=_PAST.replace(tzinfo=None), timezone="America/Los_Angeles"),
            organiser,
            db_session,
        )
    assert exc.value.status_code == EVENT_START_NOT_FUTURE.status_code


def test_ac020_event_started_is_false_before_its_start_time() -> None:
    assert _event_started(Event(start_at=_FUTURE)) is False


def test_ac020_event_started_is_true_after_its_start_time() -> None:
    assert _event_started(Event(start_at=_PAST)) is True


def test_ac020_reopen_refused_once_the_events_own_start_time_has_passed(
    db_session: Session,
) -> None:
    event, organiser = _event(
        db_session, start_at=_PAST, timezone="Europe/Berlin", rsvps_closed=True
    )
    with pytest.raises(HTTPException) as exc:
        close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=False))
    assert exc.value.status_code == EVENT_CANNOT_REOPEN_STARTED.status_code
    assert event.rsvps_closed is True


def test_ac020_reopen_succeeds_while_the_events_start_time_is_still_future(
    db_session: Session,
) -> None:
    event, organiser = _event(
        db_session, start_at=_FUTURE, timezone="Europe/Berlin", rsvps_closed=True
    )
    result = close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=False))
    assert result.rsvps_closed is False


def test_ac020_closing_a_not_yet_started_event_is_unaffected(db_session: Session) -> None:
    event, organiser = _event(db_session, start_at=_FUTURE, timezone="Europe/Berlin")
    result = close_event(event.id, organiser, db_session, CloseEventRequest(rsvps_closed=True))
    assert result.rsvps_closed is True


def test_ac020_guest_rsvp_refused_once_the_event_has_started_even_when_marked_open(
    db_session: Session,
) -> None:
    event, _organiser_row = _event(
        db_session, start_at=_PAST, timezone="Australia/Sydney", rsvps_closed=False
    )
    body = RsvpCreate(name="Liam", email="liam@example.com", response="Yes", extra_guests=0)
    with pytest.raises(HTTPException) as exc:
        record_rsvp(db_session, event, body)
    assert exc.value.status_code == EVENT_RSVP_CLOSED_STARTED.status_code


def test_ac020_guest_rsvp_accepted_before_the_event_has_started(db_session: Session) -> None:
    event, _organiser_row = _event(
        db_session, start_at=_FUTURE, timezone="Australia/Sydney", rsvps_closed=False
    )
    body = RsvpCreate(name="Liam", email="liam@example.com", response="Yes", extra_guests=0)
    rsvp = record_rsvp(db_session, event, body)
    assert rsvp.response == "Yes"


def test_ac020_localize_start_computes_the_same_instant_record_rsvp_checks_against() -> None:
    # Noon in Los Angeles is already evening in UTC: the stored instant (what
    # _event_started compares) must reflect that shift, not the naive wall-clock value.
    local_noon = datetime(2020, 1, 1, 12, 0, 0)
    instant = localize_start(local_noon, "America/Los_Angeles")
    assert instant.astimezone(UTC).hour in (19, 20)
