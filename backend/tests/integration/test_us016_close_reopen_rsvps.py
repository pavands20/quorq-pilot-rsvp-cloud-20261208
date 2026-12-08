"""US-016: Manually close and reopen RSVPs (TC-123, TC-125, TC-126).

AC-046 proves that closing RSVPs on an owned event makes the public page report RSVPs
closed and refuses both new and updated answers, leaving existing answers unchanged.
AC-047 proves that reopening a closed event whose start time has not yet passed makes the
public page open again and accepts new answers, while reopening an event whose start
time has already passed is refused and the event stays closed.

TC-126 needs an event whose start time has already passed while it is closed -- a state
the create and edit endpoints can never produce, since both refuse a start time that is
not in the future (AC-016, AC-024). That precondition is built directly through the
`db_session` fixture, the same one `client` runs against, updating only the `start_at`
column of an event made through the API.

`today's date is 2026-12-08` (the sandbox clock) is why TC-126's start time, 1 December
2026, is already passed, and why every other event's start time here is set in 2027.
"""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Event


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Spring Meetup",
        "location": "Lakeside Park",
        "description": "Bring a dish to share.",
        "start": "2027-06-20T12:00:00",
        "timezone": "Europe/Berlin",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc123_closing_rsvps_blocks_public_status_and_submissions(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Spring Meetup")
    link_token = event["linkToken"]

    first_rsvp = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert first_rsvp.status_code == 201, first_rsvp.text

    close_response = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": True})
    assert close_response.status_code == 200, close_response.text
    assert close_response.json()["rsvpsClosed"] is True

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    assert public_response.json()["rsvpOpen"] is False

    blocked_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )
    assert blocked_response.status_code == 403, blocked_response.text
    message = str(blocked_response.json()).lower()
    assert "closed" in message

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guests = rsvps_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "alice@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 1


def test_tc125_reopening_rsvps_before_start_time_allows_new_answers(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Spring Meetup")
    link_token = event["linkToken"]

    close_response = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": True})
    assert close_response.status_code == 200, close_response.text
    assert close_response.json()["rsvpsClosed"] is True

    reopen_response = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": False})
    assert reopen_response.status_code == 200, reopen_response.text
    assert reopen_response.json()["rsvpsClosed"] is False

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    assert public_response.json()["rsvpOpen"] is True

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Carol",
            "email": "carol@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )
    assert rsvp_response.status_code == 201, rsvp_response.text
    rsvp = rsvp_response.json()
    assert rsvp["response"] == "Yes"
    assert rsvp["extraGuests"] == 2

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guests = rsvps_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "carol@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 2


def test_tc126_reopening_refused_once_start_time_has_passed(
    auth_client: TestClient, db_session: Session
) -> None:
    event = _create_event(auth_client, title="Past Social")

    close_response = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": True})
    assert close_response.status_code == 200, close_response.text
    assert close_response.json()["rsvpsClosed"] is True

    # TC-126's precondition -- a closed event whose start time has already passed -- cannot
    # be reached through POST /events or PUT /events/{id}, since both refuse a start time
    # that is not in the future. Set it directly on the event already made through the API.
    stored_event = db_session.get(Event, event["id"])
    assert stored_event is not None
    stored_event.start_at = datetime(2026, 12, 1, 9, 0, 0, tzinfo=UTC)
    db_session.commit()

    reopen_response = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": False})
    assert reopen_response.status_code == 400, reopen_response.text
    message = str(reopen_response.json()).lower()
    assert "passed" in message or "started" in message

    public_response = auth_client.get(f"/public/events/{event['linkToken']}")
    assert public_response.status_code == 200, public_response.text
    assert public_response.json()["rsvpOpen"] is False
