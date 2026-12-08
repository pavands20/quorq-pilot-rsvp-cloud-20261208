"""US-017: Automatic RSVP closing after start time (TC-157, TC-159, TC-160).

AC-048 proves that once an event's start time (in its timezone) has passed, the public
event page reports RSVPs as closed with no indication that new answers can be submitted.
AC-049 proves that once the start time has passed, both a new RSVP submission and an
update to an existing RSVP are refused because RSVPs are closed.

Creating an event through POST /events refuses a start time that is not in the future
(AC-016), so the precondition of an already-passed start time is built directly through
the `db_session` fixture, the same one `client` runs against, updating only the
`start_at` column of an event made through the API -- as TC-126 of US-016 does.

`today's date is 2026-12-08` (the sandbox clock) is why this event's start time, 09:00 on
1 December 2026 Europe/London, is already passed.
"""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Event


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Team Standup",
        "location": "Lakeside Park",
        "description": "Bring a dish to share.",
        "start": "2027-06-20T12:00:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _make_past_event(auth_client: TestClient, db_session: Session, **overrides: object) -> dict:
    """An event made through the API, then moved to a start time already passed."""
    event = _create_event(auth_client, **overrides)
    stored_event = db_session.get(Event, event["id"])
    assert stored_event is not None
    stored_event.start_at = datetime(2026, 12, 1, 9, 0, 0, tzinfo=UTC)
    db_session.commit()
    return event


def test_tc157_public_event_page_shows_closed_status_after_start_time_passes(
    auth_client: TestClient, db_session: Session
) -> None:
    event = _make_past_event(auth_client, db_session, title="Team Standup")
    link_token = event["linkToken"]

    public_response = auth_client.get(f"/public/events/{link_token}")

    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    assert public_event["title"] == "Team Standup"
    assert public_event["rsvpOpen"] is False

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    rsvps_body = rsvps_response.json()
    assert rsvps_body["guests"] == []
    assert rsvps_body["headcount"] == 0


def test_tc159_submitting_a_new_rsvp_after_start_time_is_refused(
    auth_client: TestClient, db_session: Session
) -> None:
    event = _make_past_event(auth_client, db_session, title="Team Standup")
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Rahul Singh",
            "email": "rahul@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )

    assert rsvp_response.status_code == 403, rsvp_response.text
    message = str(rsvp_response.json()).lower()
    assert "closed" in message

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    emails = {r["email"] for r in rsvps_response.json()["guests"]}
    assert "rahul@example.com" not in emails


def test_tc160_updating_an_existing_rsvp_after_start_time_is_refused(
    auth_client: TestClient, db_session: Session
) -> None:
    event = _make_past_event(auth_client, db_session, title="Team Standup")
    link_token = event["linkToken"]

    # Priya's original answer was recorded before the event's start time passed; move the
    # event's start time back to the future just long enough to record it, as the earlier
    # answer could never have been submitted after closing.
    stored_event = db_session.get(Event, event["id"])
    assert stored_event is not None
    stored_event.start_at = datetime(2027, 6, 20, 12, 0, 0, tzinfo=UTC)
    db_session.commit()

    first_rsvp = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Priya Nair",
            "email": "priya@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )
    assert first_rsvp.status_code == 201, first_rsvp.text

    stored_event.start_at = datetime(2026, 12, 1, 9, 0, 0, tzinfo=UTC)
    db_session.commit()

    update_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Priya Nair",
            "email": "priya@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )

    assert update_response.status_code == 403, update_response.text
    message = str(update_response.json()).lower()
    assert "closed" in message

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    matching = [r for r in rsvps_response.json()["guests"] if r["email"] == "priya@example.com"]
    assert len(matching) == 1, rsvps_response.json()
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 2
