"""Unit tests for the public event page's query optimisation (US-025, AC-066)."""

import secrets
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import inspect

from app.auth import USER_ROLE, ensure_user, find_user
from app.database import engine
from app.models import Event
from app.routers.events import create_event
from app.routers.public_events import _find_public_event_row, get_public_event
from app.schemas_events import EventCreate

_FUTURE = datetime.now(UTC) + timedelta(days=30)


def _organiser(db_session):
    email = f"organiser-{uuid4().hex[:12]}@example.com"
    pw = secrets.token_urlsafe(16)
    ensure_user(db_session, email=email, password=pw, role=USER_ROLE)
    return find_user(db_session, email)


def _create_event(db_session):
    organiser = _organiser(db_session)
    body = EventCreate(
        title="Annual Tech Meetup",
        location="Tech Hub, 221B Baker Street",
        start=_FUTURE.replace(tzinfo=None),
        timezone="Europe/London",
        description="Join us for talks and networking",
        capacity=None,
    )
    return create_event(body, organiser, db_session), organiser


def test_ac066_link_token_lookup_is_indexed() -> None:
    indexes = inspect(engine).get_indexes("events")
    unique_constraints = inspect(engine).get_unique_constraints("events")
    indexed_columns = {
        column for item in [*indexes, *unique_constraints] for column in item["column_names"]
    }
    assert "link_token" in indexed_columns


def test_ac066_public_lookup_selects_only_required_columns(db_session) -> None:
    created, _ = _create_event(db_session)
    row = _find_public_event_row(db_session, created.link_token)
    assert set(row._mapping.keys()) == {
        "title",
        "start_at",
        "timezone",
        "location",
        "description",
        "rsvps_closed",
    }


def test_ac066_public_event_lookup_returns_within_two_seconds(db_session) -> None:
    created, _ = _create_event(db_session)

    started = time.perf_counter()
    page = get_public_event(created.link_token, db_session)
    elapsed = time.perf_counter() - started

    assert page.title == "Annual Tech Meetup"
    assert elapsed < 2.0


def test_ac066_unknown_link_lookup_also_returns_within_two_seconds(db_session) -> None:
    started = time.perf_counter()
    with pytest.raises(HTTPException) as exc_info:
        get_public_event("evt-pub-missing-404", db_session)
    elapsed = time.perf_counter() - started

    assert exc_info.value.status_code == 404
    assert elapsed < 2.0


def test_ac066_event_model_still_declares_link_token_indexed() -> None:
    column = Event.__table__.c.link_token
    assert column.unique is True
    assert column.index is True
