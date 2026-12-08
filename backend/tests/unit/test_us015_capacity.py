"""Unit tests for capacity enforcement on the public RSVP endpoint (US-015,
AC-042..AC-045).
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_FULL
from app.routers.events import create_event
from app.routers.public_events import submit_public_rsvp
from app.schemas_events import EventCreate
from app.schemas_rsvp import PublicRsvpRequest

_FUTURE = datetime.now(UTC) + timedelta(days=30)


def _organiser(db_session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _create_event(db_session, **overrides):
    organiser = _organiser(db_session)
    body = EventCreate(
        title=overrides.get("title", "Capacity Gala"),
        location=overrides.get("location", "Main Hall"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description"),
        capacity=overrides.get("capacity"),
    )
    return create_event(body, organiser, db_session)


def test_ac042_rejects_a_new_yes_answer_once_capacity_is_reached(db_session) -> None:
    created = _create_event(db_session, capacity=2)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Alice", email="alice@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    with pytest.raises(HTTPException) as exc_info:
        submit_public_rsvp(
            created.link_token,
            PublicRsvpRequest(name="Bob", email="bob@example.com", response="Yes", extra_guests=0),
            db_session,
        )

    assert exc_info.value.status_code == EVENT_FULL.status_code
    assert exc_info.value.detail == EVENT_FULL.message


def test_ac043_a_no_answer_is_accepted_once_the_event_is_at_capacity(db_session) -> None:
    created = _create_event(db_session, capacity=2)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Alice", email="alice@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Carol", email="carol@example.com", response="No", extra_guests=0),
        db_session,
    )

    assert result.response == "No"
    assert result.extra_guests == 0


def test_ac043_a_maybe_answer_is_accepted_once_the_event_is_at_capacity(db_session) -> None:
    created = _create_event(db_session, capacity=2)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Alice", email="alice@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Dana", email="dana@example.com", response="Maybe", extra_guests=0),
        db_session,
    )

    assert result.response == "Maybe"
    assert result.extra_guests == 0


def test_ac044_yes_is_never_refused_when_no_capacity_is_set(db_session) -> None:
    created = _create_event(db_session, capacity=None)
    for index in range(5):
        submit_public_rsvp(
            created.link_token,
            PublicRsvpRequest(
                name=f"Guest {index}",
                email=f"guest{index}@example.com",
                response="Yes",
                extra_guests=3,
            ),
            db_session,
        )

    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Dave", email="dave@example.com", response="Yes", extra_guests=3),
        db_session,
    )

    assert result.response == "Yes"
    assert result.extra_guests == 3


def test_ac045_changing_a_counted_yes_to_no_frees_the_headcount_for_a_later_yes(
    db_session,
) -> None:
    created = _create_event(db_session, capacity=2)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Erin", email="erin@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    with pytest.raises(HTTPException) as exc_info:
        submit_public_rsvp(
            created.link_token,
            PublicRsvpRequest(
                name="Frank", email="frank@example.com", response="Yes", extra_guests=0
            ),
            db_session,
        )
    assert exc_info.value.status_code == EVENT_FULL.status_code

    updated = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Erin", email="erin@example.com", response="No", extra_guests=0),
        db_session,
    )
    assert updated.response == "No"

    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Frank", email="frank@example.com", response="Yes", extra_guests=0),
        db_session,
    )
    assert result.response == "Yes"


def test_ac045_a_guest_updating_their_own_yes_is_not_counted_twice(db_session) -> None:
    created = _create_event(db_session, capacity=2)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Gina", email="gina@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Gina", email="gina@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    assert result.response == "Yes"
    assert result.extra_guests == 1
