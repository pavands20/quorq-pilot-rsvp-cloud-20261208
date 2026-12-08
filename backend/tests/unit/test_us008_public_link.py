"""Unit tests for the public link token (US-008, AC-021, AC-022)."""

import re
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.auth import USER_ROLE, ensure_user, find_user
from app.routers.events import create_event, generate_link_token, get_event
from app.schemas_events import EventCreate

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_TOKEN_RE = re.compile(r"^[0-9a-f]+$")


def _organiser(db_session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _create(db_session, title: str = "Workshop"):
    organiser = _organiser(db_session)
    body = EventCreate(
        title=title,
        location="Hall",
        start=_FUTURE.replace(tzinfo=None),
        timezone="Europe/London",
        description=None,
        capacity=None,
    )
    return create_event(body, organiser, db_session), organiser


def test_ac022_generate_link_token_is_at_least_20_characters_of_letters_and_numbers() -> None:
    token = generate_link_token()
    assert len(token) >= 20
    assert _TOKEN_RE.match(token)


def test_ac022_generate_link_token_produces_distinct_values() -> None:
    tokens = {generate_link_token() for _ in range(50)}
    assert len(tokens) == 50


def test_ac022_link_token_is_not_the_events_own_id(db_session) -> None:
    created, _ = _create(db_session)
    assert created.link_token != created.id


def test_ac022_two_events_get_distinct_link_tokens(db_session) -> None:
    first, organiser = _create(db_session, title="Book Club")
    body = EventCreate(
        title="Quiz Night",
        location="Pub",
        start=_FUTURE.replace(tzinfo=None),
        timezone="Europe/London",
        description=None,
        capacity=None,
    )
    second = create_event(body, organiser, db_session)
    assert first.link_token != second.link_token


def test_ac021_get_event_exposes_the_link_token(db_session) -> None:
    created, organiser = _create(db_session)
    fetched = get_event(created.id, organiser, db_session)
    assert fetched.link_token == created.link_token
    assert fetched.link_token is not None
