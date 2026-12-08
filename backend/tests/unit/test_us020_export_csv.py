"""Unit tests for the guest list CSV export endpoint (US-020, AC-055, AC-056)."""

import csv
import io
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_NOT_FOUND
from app.routers.events import create_event, download_rsvps_csv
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
        title=overrides.get("title", "Spring Meetup"),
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


def _rows(response) -> list[list[str]]:
    text = response.body.decode("utf-8") if isinstance(response.body, bytes) else response.body
    return list(csv.reader(io.StringIO(text)))


def test_ac055_csv_export_contains_full_details_for_every_guest(db_session) -> None:
    organiser, created = _create_event(db_session)
    _rsvp(db_session, created.link_token, "Luis", "luis@example.com", "Yes", 2)
    _rsvp(db_session, created.link_token, "Mia", "mia@example.com", "No", 0)
    _rsvp(db_session, created.link_token, "Omar", "omar@example.com", "Maybe", 1)

    response = download_rsvps_csv(created.id, organiser, db_session)

    assert response.status_code == 200
    assert response.media_type == "text/csv"
    rows = _rows(response)
    header, *data_rows = rows
    assert header == ["name", "email", "response", "extra_guests", "answered_at"]
    assert len(data_rows) == 3
    by_name = {row[0]: row for row in data_rows}
    assert by_name["Luis"][1:4] == ["luis@example.com", "Yes", "2"]
    assert by_name["Mia"][1:4] == ["mia@example.com", "No", "0"]
    assert by_name["Omar"][1:4] == ["omar@example.com", "Maybe", "0"]
    for row in data_rows:
        assert row[4]  # answered_at present


def test_ac056_csv_export_is_header_only_with_no_rsvps(db_session) -> None:
    organiser, created = _create_event(db_session, title="Quiet Launch")

    response = download_rsvps_csv(created.id, organiser, db_session)

    rows = _rows(response)
    assert rows == [["name", "email", "response", "extra_guests", "answered_at"]]


def test_ac055_export_for_another_organisers_event_is_refused(db_session) -> None:
    _owner, created = _create_event(db_session)
    other = _organiser(db_session)

    with pytest.raises(HTTPException) as exc_info:
        download_rsvps_csv(created.id, other, db_session)

    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc_info.value.detail == EVENT_NOT_FOUND.message
