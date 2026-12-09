"""Unit tests for guest-email privacy (US-021, AC-057, AC-058).

AC-057: the public event page never exposes a guest's name, email or any headcount,
even when RSVPs exist. AC-058: only the event's own owning organiser can see guest
emails, through the guest list endpoint or the CSV export; another organiser is
refused exactly like a 404, on the guest list, the CSV export, and the event itself.
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.auth import USER_ROLE, ensure_user, find_user
from app.errors import EVENT_NOT_FOUND
from app.routers.events import create_event, download_rsvps_csv, get_event, list_rsvps, update_event
from app.routers.public_events import get_public_event, submit_public_rsvp
from app.schemas_events import EventCreate, EventUpdate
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
        title=overrides.get("title", "Summer Picnic"),
        location=overrides.get("location", "Garden"),
        start=overrides.get("start", _FUTURE.replace(tzinfo=None)),
        timezone=overrides.get("timezone", "Europe/Berlin"),
        description=overrides.get("description"),
        capacity=overrides.get("capacity"),
    )
    return organiser, create_event(body, organiser, db_session)


def test_ac057_public_page_never_includes_guest_name_email_or_headcount(db_session) -> None:
    _organiser_user, created = _create_event(db_session)
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Bob", email="bob@example.com", response="Yes", extra_guests=2),
        db_session,
    )

    page = get_public_event(created.link_token, db_session)

    fields = set(page.model_dump().keys())
    assert fields == {"title", "start", "timezone", "location", "description", "rsvp_open"}
    dumped = str(page.model_dump())
    assert "Bob" not in dumped
    assert "bob@example.com" not in dumped
    assert "headcount" not in dumped
    assert "yes_count" not in dumped


def test_ac058_owning_organiser_sees_guest_emails_in_guest_list(db_session) -> None:
    organiser, created = _create_event(db_session, title="Team Offsite")
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Dan", email="dan@example.com", response="Yes"),
        db_session,
    )

    result = list_rsvps(created.id, organiser, db_session)

    emails = {guest.email for guest in result.guests}
    assert "dan@example.com" in emails


def test_ac058_owning_organiser_sees_guest_emails_in_csv_export(db_session) -> None:
    organiser, created = _create_event(db_session, title="Fundraiser Dinner")
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Hana", email="hana@example.com", response="Yes", extra_guests=0),
        db_session,
    )

    response = download_rsvps_csv(created.id, organiser, db_session)

    assert "hana@example.com" in response.body.decode()


def test_ac058_a_non_owning_organiser_is_refused_the_guest_list(db_session) -> None:
    _owner, created = _create_event(db_session, title="Team Offsite")
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Dan", email="dan@example.com", response="Yes"),
        db_session,
    )
    other = _organiser(db_session)

    with pytest.raises(HTTPException) as exc_info:
        list_rsvps(created.id, other, db_session)

    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc_info.value.detail == EVENT_NOT_FOUND.message


def test_ac058_a_non_owning_organiser_is_refused_the_csv_export(db_session) -> None:
    _owner, created = _create_event(db_session, title="Fundraiser Dinner")
    submit_public_rsvp(
        created.link_token,
        PublicRsvpRequest(name="Hana", email="hana@example.com", response="Yes"),
        db_session,
    )
    other = _organiser(db_session)

    with pytest.raises(HTTPException) as exc_info:
        download_rsvps_csv(created.id, other, db_session)

    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code
    assert exc_info.value.detail == EVENT_NOT_FOUND.message


def test_ac058_a_non_owning_organiser_cannot_view_or_edit_the_event_itself(db_session) -> None:
    _owner, created = _create_event(db_session, title="Garden Party")
    other = _organiser(db_session)

    with pytest.raises(HTTPException) as exc_info:
        get_event(created.id, other, db_session)
    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code

    with pytest.raises(HTTPException) as exc_info:
        update_event(created.id, EventUpdate(title="Hacked Title"), other, db_session)
    assert exc_info.value.status_code == EVENT_NOT_FOUND.status_code
