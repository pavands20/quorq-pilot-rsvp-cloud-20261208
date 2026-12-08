"""Unit tests for filtering the guest list by response (US-019, AC-053, AC-054)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.auth import USER_ROLE, ensure_user, find_user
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
        title=overrides.get("title", "Summer Launch Party"),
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


def _seed_mixed_guests(db_session):
    organiser, created = _create_event(db_session)
    _rsvp(db_session, created.link_token, "Luis", "luis@example.com", "Yes")
    _rsvp(db_session, created.link_token, "Maria", "maria@example.com", "No")
    _rsvp(db_session, created.link_token, "Carlos", "carlos@example.com", "Maybe")
    _rsvp(db_session, created.link_token, "Ana", "ana@example.com", "Yes")
    return organiser, created


def test_ac053_filtering_by_yes_returns_only_yes_responders(db_session) -> None:
    organiser, created = _seed_mixed_guests(db_session)

    result = list_rsvps(created.id, organiser, db_session, response="Yes")

    assert {guest.name for guest in result.guests} == {"Luis", "Ana"}
    assert all(guest.response == "Yes" for guest in result.guests)


def test_ac053_filtering_by_no_returns_only_no_responders(db_session) -> None:
    organiser, created = _seed_mixed_guests(db_session)

    result = list_rsvps(created.id, organiser, db_session, response="No")

    assert {guest.name for guest in result.guests} == {"Maria"}
    assert all(guest.response == "No" for guest in result.guests)


def test_ac053_filtering_by_maybe_returns_only_maybe_responders(db_session) -> None:
    organiser, created = _seed_mixed_guests(db_session)

    result = list_rsvps(created.id, organiser, db_session, response="Maybe")

    assert {guest.name for guest in result.guests} == {"Carlos"}
    assert all(guest.response == "Maybe" for guest in result.guests)


def test_ac053_headcount_is_unaffected_by_the_filter(db_session) -> None:
    organiser, created = _seed_mixed_guests(db_session)

    filtered = list_rsvps(created.id, organiser, db_session, response="Yes")
    unfiltered = list_rsvps(created.id, organiser, db_session)

    assert filtered.headcount == unfiltered.headcount == 2


def test_ac054_clearing_the_filter_shows_all_responders_again(db_session) -> None:
    organiser, created = _seed_mixed_guests(db_session)

    list_rsvps(created.id, organiser, db_session, response="Yes")
    result = list_rsvps(created.id, organiser, db_session)

    assert {guest.name for guest in result.guests} == {"Luis", "Maria", "Carlos", "Ana"}
    assert result.headcount == 2
