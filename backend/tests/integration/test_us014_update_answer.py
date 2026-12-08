"""US-014: Update an answer by re-using the same email (TC-111, TC-113).

AC-040 proves that a repeat RSVP submission with the same email updates the prior
entry rather than adding a second one, and the answer time reflects the update.
AC-041 proves that an RSVP with an email not used before on the event creates a new
entry, leaving existing entries unchanged.
"""

import time

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Autumn Meetup",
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


def test_tc111_resubmitting_rsvp_with_same_email_updates_existing_entry(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Autumn Meetup")
    link_token = event["linkToken"]

    first_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )
    assert first_response.status_code == 201, first_response.text

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    guests = list_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "bob@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 2
    assert stored["answeredAt"]
    first_answered_at = stored["answeredAt"]

    time.sleep(1)

    second_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )
    assert second_response.status_code == 201, second_response.text
    rsvp = second_response.json()
    assert rsvp["response"] == "No"
    assert rsvp["extraGuests"] == 0

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    guests = list_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "bob@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "No"
    assert stored["extraGuests"] == 0
    assert stored["answeredAt"]
    assert stored["answeredAt"] > first_answered_at


def test_tc113_submitting_rsvp_with_new_email_creates_separate_entry(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Spring Fest")
    link_token = event["linkToken"]

    first_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert first_response.status_code == 201, first_response.text

    second_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Carol",
            "email": "carol@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert second_response.status_code == 201, second_response.text
    rsvp = second_response.json()
    assert rsvp["response"] == "Yes"
    assert rsvp["extraGuests"] == 1

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    rsvps = list_response.json()["guests"]

    alice_matching = [r for r in rsvps if r["email"] == "alice@example.com"]
    assert len(alice_matching) == 1, rsvps
    assert alice_matching[0]["response"] == "Yes"
    assert alice_matching[0]["extraGuests"] == 0

    carol_matching = [r for r in rsvps if r["email"] == "carol@example.com"]
    assert len(carol_matching) == 1, rsvps
    assert carol_matching[0]["response"] == "Yes"
    assert carol_matching[0]["extraGuests"] == 1
