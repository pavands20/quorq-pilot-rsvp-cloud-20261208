"""Unit tests for the public RSVP submission endpoint (US-013, AC-036..AC-039)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from app.auth import USER_ROLE, ensure_user, find_user
from app.models import Rsvp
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
        title=overrides.get("title", "Summer Picnic"),
        location=overrides.get("location", "Riverside Park"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description", "Bring a blanket."),
        capacity=overrides.get("capacity"),
    )
    return create_event(body, organiser, db_session)


def test_ac036_a_valid_yes_rsvp_with_extra_guests_is_recorded(db_session) -> None:
    created = _create_event(db_session)
    before = datetime.now(UTC)
    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Alice Chen", email="alice.chen@example.com", response="Yes", extra_guests=2
        ),
        db_session,
    )
    assert result.name == "Alice Chen"
    assert result.email == "alice.chen@example.com"
    assert result.response == "Yes"
    assert result.extra_guests == 2
    assert result.answered_at >= before

    stored = db_session.scalars(select(Rsvp).where(Rsvp.email == "alice.chen@example.com")).one()
    assert stored.response == "Yes"
    assert stored.extra_guests == 2


def test_ac037_rejects_a_missing_name(db_session) -> None:
    with pytest.raises(ValidationError):
        PublicRsvpRequest(name="", email="carol.ng@example.com", response="Yes", extra_guests=1)


def test_ac037_rejects_a_blank_name(db_session) -> None:
    with pytest.raises(ValidationError):
        PublicRsvpRequest(name="   ", email="carol.ng@example.com", response="Yes", extra_guests=1)


def test_ac037_rejects_an_invalid_email_format(db_session) -> None:
    with pytest.raises(ValidationError):
        PublicRsvpRequest(
            name="Dana Lee", email="dana.lee-at-example.com", response="Maybe", extra_guests=0
        )


def test_ac037_invalid_submission_is_never_recorded(db_session) -> None:
    created = _create_event(db_session)
    with pytest.raises(ValidationError):
        PublicRsvpRequest(name="", email="carol.ng@example.com", response="Yes", extra_guests=1)
    stored = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert stored == []


def test_ac038_extra_guests_ignored_and_zeroed_for_a_no_response(db_session) -> None:
    created = _create_event(db_session)
    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Grace Kim", email="grace.kim@example.com", response="No", extra_guests=4
        ),
        db_session,
    )
    assert result.response == "No"
    assert result.extra_guests == 0


def test_ac038_extra_guests_ignored_and_zeroed_for_a_maybe_response(db_session) -> None:
    created = _create_event(db_session)
    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Ida Reyes", email="ida.reyes@example.com", response="Maybe", extra_guests=5
        ),
        db_session,
    )
    assert result.response == "Maybe"
    assert result.extra_guests == 0


def test_ac039_rejects_extra_guests_above_five_for_yes(db_session) -> None:
    with pytest.raises(ValidationError):
        PublicRsvpRequest(
            name="Ivy Nguyen", email="ivy.nguyen@example.com", response="Yes", extra_guests=6
        )


def test_ac039_rejects_negative_extra_guests_for_yes(db_session) -> None:
    with pytest.raises(ValidationError):
        PublicRsvpRequest(
            name="Jack Lin", email="jack.lin@example.com", response="Yes", extra_guests=-1
        )


def test_ac039_accepts_extra_guests_at_the_boundaries(db_session) -> None:
    low = PublicRsvpRequest(name="Low", email="low@example.com", response="Yes", extra_guests=0)
    high = PublicRsvpRequest(name="High", email="high@example.com", response="Yes", extra_guests=5)
    assert low.extra_guests == 0
    assert high.extra_guests == 5


def test_ac039_rejected_submission_is_never_recorded(db_session) -> None:
    created = _create_event(db_session)
    with pytest.raises(ValidationError):
        PublicRsvpRequest(
            name="Ivy Nguyen", email="ivy.nguyen@example.com", response="Yes", extra_guests=6
        )
    stored = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert stored == []


def test_ac036_a_second_answer_from_the_same_email_updates_the_earlier_rsvp(db_session) -> None:
    created = _create_event(db_session)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Alice Chen", email="alice.chen@example.com", response="Maybe", extra_guests=0
        ),
        db_session,
    )
    result = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Alice Chen", email="alice.chen@example.com", response="Yes", extra_guests=3
        ),
        db_session,
    )
    assert result.response == "Yes"
    assert result.extra_guests == 3
    stored = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert len(stored) == 1


def test_ac036_unknown_link_token_is_refused(db_session) -> None:
    with pytest.raises(HTTPException) as exc_info:
        submit_public_rsvp(
            "no-such-token-000000",
            PublicRsvpRequest(
                name="Nobody", email="nobody@example.com", response="Yes", extra_guests=0
            ),
            db_session,
        )
    assert exc_info.value.status_code == 404
