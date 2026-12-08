"""Unit tests for the public event page endpoint (US-012, AC-033..AC-035)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.auth import USER_ROLE, ensure_user, find_user
from app.models import Event
from app.routers.events import create_event, record_rsvp
from app.routers.public_events import get_public_event
from app.schemas_events import EventCreate, RsvpCreate

_FUTURE = datetime.now(UTC) + timedelta(days=30)


def _organiser(db_session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _create_event(db_session, **overrides):
    organiser = _organiser(db_session)
    body = EventCreate(
        title=overrides.get("title", "Riverside Picnic"),
        location=overrides.get("location", "Riverside Park, Berlin"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description", "Bring your own blanket and snacks."),
        capacity=None,
    )
    created = create_event(body, organiser, db_session)
    return created, organiser


def test_ac033_returns_title_date_start_location_description_and_rsvp_status(db_session) -> None:
    created, _ = _create_event(db_session)
    page = get_public_event(created.link_token, db_session)
    assert page.title == "Riverside Picnic"
    assert page.location == "Riverside Park, Berlin"
    assert page.description == "Bring your own blanket and snacks."
    assert page.timezone == "Europe/Berlin"
    assert page.start is not None
    assert page.rsvp_open is True


def test_ac033_rsvp_open_reflects_a_closed_event(db_session) -> None:
    created, _ = _create_event(db_session)
    event = db_session.get(Event, created.id)
    event.rsvps_closed = True
    db_session.commit()
    page = get_public_event(created.link_token, db_session)
    assert page.rsvp_open is False


def test_ac034_hides_guest_names_emails_and_headcount(db_session) -> None:
    created, _ = _create_event(db_session)
    event = db_session.get(Event, created.id)
    record_rsvp(
        db_session,
        event,
        RsvpCreate(name="Alice", email="alice@example.com", response="Yes", extra_guests=1),
    )
    record_rsvp(
        db_session,
        event,
        RsvpCreate(name="Bob", email="bob@example.com", response="No"),
    )
    record_rsvp(
        db_session,
        event,
        RsvpCreate(name="Carol", email="carol@example.com", response="Maybe"),
    )

    page = get_public_event(created.link_token, db_session)

    fields = set(page.model_dump().keys())
    assert fields == {"title", "start", "timezone", "location", "description", "rsvp_open"}
    dumped = str(page.model_dump())
    assert "Alice" not in dumped
    assert "alice@example.com" not in dumped
    assert "Bob" not in dumped
    assert "Carol" not in dumped


def test_ac035_unknown_link_token_returns_not_found(db_session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        get_public_event("pub-doesnotexist000", db_session)
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Event not found."


def test_ac035_deleted_events_link_returns_not_found(db_session) -> None:
    created, _ = _create_event(db_session)
    link_token = created.link_token
    event = db_session.get(Event, created.id)
    db_session.delete(event)
    db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        get_public_event(link_token, db_session)
    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Event not found."
