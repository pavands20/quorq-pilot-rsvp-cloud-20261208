"""Unit tests for GET /events: the organiser's own events list (US-011.1, AC-030..AC-032)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.models import Event, Rsvp
from app.routers.events import list_events

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_SOON = datetime.now(UTC) + timedelta(days=5)
_PAST = datetime.now(UTC) - timedelta(days=30)
_RECENT_PAST = datetime.now(UTC) - timedelta(days=5)


def _organiser(db_session: Session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _event(db_session: Session, organiser=None, **overrides: object) -> Event:
    organiser = organiser or _organiser(db_session)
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


def _rsvp(db_session: Session, event: Event, response: str, **overrides: object) -> Rsvp:
    data: dict[str, object] = {
        "id": str(uuid4()),
        "event_id": event.id,
        "name": "Guest",
        "email": f"guest-{uuid4().hex[:8]}@example.com",
        "response": response,
        "extra_guests": 0,
        "answered_at": datetime.now(UTC),
    }
    data.update(overrides)
    rsvp = Rsvp(**data)
    db_session.add(rsvp)
    db_session.commit()
    return rsvp


def test_ac030_lists_only_the_signed_in_organisers_own_events(db_session: Session) -> None:
    alice = _organiser(db_session)
    bob = _organiser(db_session)
    _event(db_session, organiser=alice, title="Team Standup")
    _event(db_session, organiser=bob, title="Board Meeting")

    result = list_events(alice, db_session)

    assert len(result) == 1
    assert result[0].title == "Team Standup"


def test_ac030_each_event_shows_date_title_and_yes_no_maybe_counts(db_session: Session) -> None:
    organiser = _organiser(db_session)
    event = _event(db_session, organiser=organiser, title="Team Standup", start_at=_FUTURE)
    _rsvp(db_session, event, "Yes")
    _rsvp(db_session, event, "Yes")
    _rsvp(db_session, event, "Yes")
    _rsvp(db_session, event, "No")
    _rsvp(db_session, event, "Maybe")
    _rsvp(db_session, event, "Maybe")

    result = list_events(organiser, db_session)

    assert len(result) == 1
    item = result[0]
    assert item.title == "Team Standup"
    assert item.start is not None
    assert item.yes_count == 3
    assert item.no_count == 1
    assert item.maybe_count == 2


def test_ac031_upcoming_events_are_listed_before_past_events(db_session: Session) -> None:
    organiser = _organiser(db_session)
    past = _event(db_session, organiser=organiser, title="Book Club", start_at=_PAST)
    upcoming = _event(db_session, organiser=organiser, title="Team Standup", start_at=_FUTURE)

    result = list_events(organiser, db_session)

    assert [item.id for item in result] == [upcoming.id, past.id]


def test_ac031_upcoming_events_are_sorted_soonest_first(db_session: Session) -> None:
    organiser = _organiser(db_session)
    later = _event(db_session, organiser=organiser, title="Later", start_at=_FUTURE)
    sooner = _event(db_session, organiser=organiser, title="Sooner", start_at=_SOON)

    result = list_events(organiser, db_session)

    assert [item.id for item in result] == [sooner.id, later.id]


def test_ac031_past_events_are_sorted_most_recent_first(db_session: Session) -> None:
    organiser = _organiser(db_session)
    longer_ago = _event(db_session, organiser=organiser, title="Older", start_at=_PAST)
    recent = _event(db_session, organiser=organiser, title="Recent", start_at=_RECENT_PAST)

    result = list_events(organiser, db_session)

    assert [item.id for item in result] == [recent.id, longer_ago.id]


def test_ac032_an_organiser_with_no_events_sees_an_empty_list(db_session: Session) -> None:
    organiser = _organiser(db_session)

    result = list_events(organiser, db_session)

    assert result == []
