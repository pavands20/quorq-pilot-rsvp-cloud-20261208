"""Unit tests for re-answering with the same email (US-014, AC-040, AC-041).

`record_rsvp` (app/routers/events.py) already looks up any existing row for the
event+email pair before deciding whether to update or insert; these tests pin that
behaviour down from the acceptance criteria rather than from the implementation.
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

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
        title=overrides.get("title", "Autumn Meetup"),
        location=overrides.get("location", "Hall B"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description", None),
        capacity=overrides.get("capacity", 50),
    )
    return create_event(body, organiser, db_session)


def test_ac040_resubmitting_with_the_same_email_updates_the_existing_entry(db_session) -> None:
    created = _create_event(db_session)

    first = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Bob", email="bob@example.com", response="Yes", extra_guests=2),
        db_session,
    )
    assert first.response == "Yes"
    assert first.extra_guests == 2
    t1 = first.answered_at

    second = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Bob", email="bob@example.com", response="No", extra_guests=0),
        db_session,
    )

    assert second.id == first.id
    assert second.response == "No"
    assert second.extra_guests == 0
    assert second.answered_at > t1

    stored = db_session.scalars(
        select(Rsvp).where(Rsvp.event_id == created.id, Rsvp.email == "bob@example.com")
    ).all()
    assert len(stored) == 1
    assert stored[0].response == "No"
    assert stored[0].extra_guests == 0


def test_ac040_the_answer_time_reflects_the_update(db_session) -> None:
    created = _create_event(db_session)

    first = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Bob", email="bob@example.com", response="Maybe", extra_guests=0),
        db_session,
    )
    stored_first = db_session.scalars(select(Rsvp).where(Rsvp.id == first.id)).one()
    original_answered_at = stored_first.answered_at

    second = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Bob", email="bob@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    assert second.answered_at >= original_answered_at
    db_session.refresh(stored_first)
    assert stored_first.answered_at == second.answered_at


def test_ac041_an_email_not_used_before_creates_a_new_entry(db_session) -> None:
    created = _create_event(db_session)

    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Alice", email="alice@example.com", response="Yes", extra_guests=0),
        db_session,
    )
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Carol", email="carol@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    stored = db_session.scalars(select(Rsvp).where(Rsvp.event_id == created.id)).all()
    emails = {rsvp.email: rsvp for rsvp in stored}
    assert len(stored) == 2
    assert emails["alice@example.com"].response == "Yes"
    assert emails["alice@example.com"].extra_guests == 0
    assert emails["carol@example.com"].response == "Yes"
    assert emails["carol@example.com"].extra_guests == 1


def test_ac041_an_existing_entry_is_unchanged_by_a_different_emails_submission(db_session) -> None:
    created = _create_event(db_session)

    first = submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Alice", email="alice@example.com", response="Yes", extra_guests=0),
        db_session,
    )

    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Carol", email="carol@example.com", response="Yes", extra_guests=1),
        db_session,
    )

    stored_alice = db_session.scalars(select(Rsvp).where(Rsvp.id == first.id)).one()
    assert stored_alice.response == "Yes"
    assert stored_alice.extra_guests == 0
    assert stored_alice.email == "alice@example.com"
