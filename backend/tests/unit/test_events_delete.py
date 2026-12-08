"""Unit tests for DELETE /events/{id} (US-010.1, AC-026..AC-029)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_NOT_FOUND
from app.models import Event, Rsvp
from app.routers.events import delete_event, get_event, owned_event
from app.schemas_events import DeleteEventResponse

_FUTURE = datetime.now(UTC) + timedelta(days=30)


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
        "title": "Team Offsite",
        "description": "Annual offsite",
        "location": "Lakeside Lodge",
        "start_at": _FUTURE,
        "timezone": "Europe/London",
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


def _rsvp(db_session: Session, event: Event, **overrides: object) -> Rsvp:
    data: dict[str, object] = {
        "id": str(uuid4()),
        "event_id": event.id,
        "name": "Carol",
        "email": "carol@example.com",
        "response": "Yes",
        "extra_guests": 0,
        "answered_at": datetime.now(UTC),
    }
    data.update(overrides)
    rsvp = Rsvp(**data)
    db_session.add(rsvp)
    db_session.commit()
    return rsvp


def test_ac026_viewing_an_event_before_deletion_does_not_remove_it(db_session: Session) -> None:
    event, organiser = _event(db_session)
    first = get_event(event.id, organiser, db_session)
    second = get_event(event.id, organiser, db_session)
    assert first == second
    assert db_session.get(Event, event.id) is not None


def test_ac027_confirmed_deletion_removes_the_event(db_session: Session) -> None:
    event, organiser = _event(db_session)
    result = delete_event(event.id, organiser, db_session)
    assert isinstance(result, DeleteEventResponse)
    assert db_session.get(Event, event.id) is None


def test_ac027_confirmed_deletion_cascades_its_rsvps(db_session: Session) -> None:
    event, organiser = _event(db_session)
    _rsvp(db_session, event, email="carol@example.com")
    _rsvp(db_session, event, email="dave@example.com", response="No")
    delete_event(event.id, organiser, db_session)
    remaining = db_session.scalars(select(Rsvp).where(Rsvp.event_id == event.id)).all()
    assert remaining == []


def test_ac027_deleted_event_is_no_longer_reachable_by_id(db_session: Session) -> None:
    event, organiser = _event(db_session)
    delete_event(event.id, organiser, db_session)
    with pytest.raises(HTTPException) as exc:
        get_event(event.id, organiser, db_session)
    assert exc.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc.value.detail == EVENT_NOT_FOUND.message


def test_ac027_deleted_events_public_link_no_longer_resolves(db_session: Session) -> None:
    event, organiser = _event(db_session)
    link_token = event.link_token
    delete_event(event.id, organiser, db_session)
    found = db_session.scalars(select(Event).where(Event.link_token == link_token)).first()
    assert found is None


def test_ac028_no_delete_request_leaves_the_event_and_rsvps_unchanged(
    db_session: Session,
) -> None:
    event, organiser = _event(db_session)
    _rsvp(db_session, event, email="carol@example.com")
    _rsvp(db_session, event, email="dave@example.com", response="No")
    first = get_event(event.id, organiser, db_session)
    second = get_event(event.id, organiser, db_session)
    assert first == second
    rsvps = db_session.scalars(select(Rsvp).where(Rsvp.event_id == event.id)).all()
    assert len(rsvps) == 2


def test_ac029_deleting_another_organisers_event_is_refused(db_session: Session) -> None:
    owner_event, _owner = _event(db_session, title="Board Meeting")
    _other_event, other_organiser = _event(db_session)
    with pytest.raises(HTTPException) as exc:
        delete_event(owner_event.id, other_organiser, db_session)
    assert exc.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc.value.detail == EVENT_NOT_FOUND.message
    assert db_session.get(Event, owner_event.id) is not None


def test_ac029_the_owner_still_sees_their_event_after_a_refused_attempt(
    db_session: Session,
) -> None:
    owner_event, owner = _event(db_session, title="Board Meeting")
    _other_event, other_organiser = _event(db_session)
    with pytest.raises(HTTPException):
        delete_event(owner_event.id, other_organiser, db_session)
    result = owned_event(db_session, owner, owner_event.id)
    assert result.title == "Board Meeting"
