"""Unit tests for the guest list endpoint (US-018, AC-050..AC-052)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_NOT_FOUND
from app.routers.events import create_event, list_rsvps
from app.routers.public_events import submit_public_rsvp
from app.schemas_events import EventCreate
from app.schemas_rsvp import PublicRsvpRequest

_FUTURE = datetime.now(UTC) + timedelta(days=30)


def _organiser(db_session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _create_event(db_session, organiser=None, **overrides):
    organiser = organiser or _organiser(db_session)
    body = EventCreate(
        title=overrides.get("title", "Summer BBQ"),
        location=overrides.get("location", "Garden"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description"),
        capacity=overrides.get("capacity"),
    )
    return organiser, create_event(body, organiser, db_session)


def _rsvp(db_session, link_token, name, email, response, extra_guests=0):
    return submit_public_rsvp(
        link_token,
        PublicRsvpRequest(name=name, email=email, response=response, extra_guests=extra_guests),
        db_session,
    )


def test_ac050_guest_list_shows_full_details_and_correct_headcount(db_session) -> None:
    organiser, created = _create_event(db_session)
    _rsvp(db_session, created.link_token, "Priya", "priya@example.com", "Yes", 2)
    _rsvp(db_session, created.link_token, "Omar", "omar@example.com", "No", 0)
    _rsvp(db_session, created.link_token, "Sara", "sara@example.com", "Maybe", 0)
    _rsvp(db_session, created.link_token, "Leo", "leo@example.com", "Yes", 1)

    result = list_rsvps(created.id, organiser, db_session)

    assert {guest.name for guest in result.guests} == {"Priya", "Omar", "Sara", "Leo"}
    priya = next(guest for guest in result.guests if guest.name == "Priya")
    assert priya.email == "priya@example.com"
    assert priya.response == "Yes"
    assert priya.extra_guests == 2
    assert priya.answered_at is not None
    assert result.headcount == 5


def test_ac051_access_is_refused_for_a_non_owning_organiser(db_session) -> None:
    _owner, created = _create_event(db_session)
    other = _organiser(db_session)

    with pytest.raises(HTTPException) as exc_info:
        list_rsvps(created.id, other, db_session)

    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc_info.value.detail == EVENT_NOT_FOUND.message


def test_ac052_guest_list_is_empty_with_zero_headcount_when_there_are_no_rsvps(
    db_session,
) -> None:
    organiser, created = _create_event(db_session, title="Empty Mixer")

    result = list_rsvps(created.id, organiser, db_session)

    assert result.guests == []
    assert result.headcount == 0
