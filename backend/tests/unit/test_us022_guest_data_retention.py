"""Unit tests for US-022: guest data retention and no verification workflow.

AC-060: deleting an event cascades to remove its guest RSVP data.
AC-061: RSVPs are accepted (created or updated) without any email ownership or
confirmation check: the same `record_rsvp` logic that stores a first-time answer
accepts a re-submission with the same email and updates it in place, with nothing
that would represent a verification step.
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

from app.auth import USER_ROLE, ensure_user, find_user
from app.models import Event, Rsvp
from app.routers.events import create_event, delete_event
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
        title=overrides.get("title", "Spring Gala"),
        location=overrides.get("location", "Main Hall"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description", None),
        capacity=overrides.get("capacity", 100),
    )
    return create_event(body, organiser, db_session), organiser


def test_ac060_deleting_an_event_removes_its_guest_rsvp_data(db_session) -> None:
    created, organiser = _create_event(db_session)

    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Omar Faris", email="omar.faris@example.com", response="Yes", extra_guests=2
        ),
        db_session,
    )
    stored_before = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert len(stored_before) == 1

    delete_event(created.id, organiser, db_session)

    assert db_session.get(Event, created.id) is None
    remaining = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    assert remaining == []


def test_ac061_a_first_time_rsvp_is_accepted_with_no_verification_step(db_session) -> None:
    created, _organiser = _create_event(db_session)

    rsvp = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Test Guest", email="random.guest@example.com", response="Yes", extra_guests=0
        ),
        db_session,
    )

    # Recorded immediately as a confirmed answer: no pending/unverified status field exists.
    assert rsvp.name == "Test Guest"
    assert rsvp.email == "random.guest@example.com"
    assert rsvp.response == "Yes"
    stored = db_session.scalars(
        select(Rsvp).where(Rsvp.event_id == created.id, Rsvp.email == "random.guest@example.com")
    ).one()
    assert stored.response == "Yes"


def test_ac061_resubmitting_with_the_same_email_updates_without_an_ownership_check(
    db_session,
) -> None:
    created, _organiser = _create_event(db_session)

    first = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Alex Rowe", email="alex.rowe@example.com", response="Yes", extra_guests=2
        ),
        db_session,
    )

    second = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(
            name="Alex Rowe", email="alex.rowe@example.com", response="No", extra_guests=0
        ),
        db_session,
    )

    assert second.id == first.id
    assert second.response == "No"
    assert second.extra_guests == 0

    stored = db_session.scalars(
        select(Rsvp).where(Rsvp.event_id == created.id, Rsvp.email == "alex.rowe@example.com")
    ).all()
    assert len(stored) == 1
    assert stored[0].response == "No"
    assert stored[0].extra_guests == 0
