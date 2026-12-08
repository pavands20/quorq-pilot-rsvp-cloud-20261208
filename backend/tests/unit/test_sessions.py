"""Unit tests for US-024.2: session lifecycle enforcement (AC-065)."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.auth import (
    SESSION_INACTIVITY_WINDOW,
    USER_ROLE,
    create_session,
    ensure_user,
    find_user,
    revoke_session,
    validate_session,
)
from app.models import Session as SessionRecord


def _email() -> str:
    return f"organiser-{uuid4().hex[:12]}@example.com"


def _new_organiser(db_session: DbSession):
    email = _email()
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(16), role=USER_ROLE)
    db_session.flush()
    return find_user(db_session, email)


def test_ac065_a_freshly_started_session_is_accepted(db_session: DbSession) -> None:
    organiser = _new_organiser(db_session)

    token = create_session(db_session, organiser)

    resolved = validate_session(db_session, token)
    assert resolved is not None
    assert resolved.id == organiser.id


def test_ac065_an_unknown_token_is_rejected(db_session: DbSession) -> None:
    assert validate_session(db_session, "not-a-real-token") is None


def test_ac065_a_signed_out_session_is_rejected(db_session: DbSession) -> None:
    organiser = _new_organiser(db_session)
    token = create_session(db_session, organiser)

    revoke_session(db_session, token)

    assert validate_session(db_session, token) is None


def test_ac065_signing_out_an_unknown_token_does_not_raise(db_session: DbSession) -> None:
    revoke_session(db_session, "not-a-real-token")  # must not raise


def test_ac065_a_session_for_a_removed_account_is_rejected(db_session: DbSession) -> None:
    organiser = _new_organiser(db_session)
    token = create_session(db_session, organiser)
    db_session.flush()

    db_session.delete(organiser)
    db_session.flush()

    assert validate_session(db_session, token) is None


def test_ac065_a_session_expired_through_inactivity_is_rejected(db_session: DbSession) -> None:
    organiser = _new_organiser(db_session)
    token = create_session(db_session, organiser)
    db_session.flush()

    record = db_session.scalars(select(SessionRecord).where(SessionRecord.token == token)).first()
    record.last_activity_at = datetime.now(UTC) - SESSION_INACTIVITY_WINDOW - timedelta(minutes=1)
    db_session.flush()

    assert validate_session(db_session, token) is None


def test_ac065_using_a_session_slides_its_activity_window_forward(db_session: DbSession) -> None:
    organiser = _new_organiser(db_session)
    token = create_session(db_session, organiser)
    db_session.flush()

    record = db_session.scalars(select(SessionRecord).where(SessionRecord.token == token)).first()
    stale = datetime.now(UTC) - SESSION_INACTIVITY_WINDOW + timedelta(minutes=5)
    record.last_activity_at = stale
    db_session.flush()

    assert validate_session(db_session, token) is not None

    db_session.refresh(record)
    assert record.last_activity_at > stale
