"""US-010: Delete my own event with confirmation (TC-073, TC-075, TC-077, TC-079).

AC-026 proves that viewing an event's details, which is what the app does to show a
confirmation prompt before deletion, never removes the event itself. AC-027 proves that
once the organiser confirms, the event and all of its RSVPs are permanently removed and
its public link no longer resolves. AC-028 proves that when the organiser cancels (no
delete request is ever sent), the event and its RSVPs are left exactly as they were.
AC-029 and NFR-006 prove that an organiser cannot delete another organiser's event, and
that event is left intact.
"""

import secrets

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Team Offsite",
        "location": "Lakeside Lodge",
        "description": "Annual team offsite and planning session",
        "start": "2027-06-15T09:00:00",
        "timezone": "Europe/London",
        "capacity": 40,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _add_rsvp(signed_in: TestClient, event_id: str, **overrides: object) -> dict:
    payload = {
        "name": "Carol",
        "email": "carol@example.com",
        "response": "yes",
    }
    payload.update(overrides)
    response = signed_in.post(f"/events/{event_id}/rsvps", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc073_viewing_an_event_before_deletion_does_not_remove_it(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    listed = next((e for e in list_response.json() if e["id"] == event["id"]), None)
    assert listed is not None, "Team Offsite is missing from the owner's list"
    assert listed["title"] == "Team Offsite"

    first_get_response = auth_client.get(f"/events/{event['id']}")
    assert first_get_response.status_code == 200, first_get_response.text
    first_details = first_get_response.json()
    assert first_details["title"] == "Team Offsite"

    second_get_response = auth_client.get(f"/events/{event['id']}")
    assert second_get_response.status_code == 200, second_get_response.text
    second_details = second_get_response.json()
    assert second_details == first_details


def test_tc075_confirmed_deletion_permanently_removes_the_event_and_its_rsvps(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]
    _add_rsvp(auth_client, event["id"], name="Carol", email="carol@example.com", response="yes")
    _add_rsvp(auth_client, event["id"], name="Dave", email="dave@example.com", response="no")

    delete_response = auth_client.delete(f"/events/{event['id']}")
    assert delete_response.status_code in (200, 204), delete_response.text

    get_response = auth_client.get(f"/events/{event['id']}")
    assert get_response.status_code == 404, get_response.text

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code in (403, 404), rsvps_response.text

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 404, public_response.text


def test_tc077_cancelling_deletion_leaves_the_event_and_rsvps_unchanged(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    _add_rsvp(auth_client, event["id"], name="Carol", email="carol@example.com", response="yes")
    _add_rsvp(auth_client, event["id"], name="Dave", email="dave@example.com", response="no")

    first_get_response = auth_client.get(f"/events/{event['id']}")
    assert first_get_response.status_code == 200, first_get_response.text
    first_details = first_get_response.json()

    second_get_response = auth_client.get(f"/events/{event['id']}")
    assert second_get_response.status_code == 200, second_get_response.text
    second_details = second_get_response.json()
    assert second_details == first_details

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guest_list = rsvps_response.json()
    guests = guest_list["guests"]
    assert len(guests) == 2
    names = {g["name"] for g in guests}
    assert names == {"Carol", "Dave"}
    assert guest_list["headcount"] == 1


def test_tc079_deleting_another_organisers_event_is_refused(
    client: TestClient, auth_client: TestClient
) -> None:
    bob_email = f"bob-{secrets.token_urlsafe(8)}@example.com"
    bob_pw = secrets.token_urlsafe(16)
    signup_response = client.post("/auth/sign-up", json={"email": bob_email, "password": bob_pw})
    assert signup_response.status_code in (200, 201), signup_response.text
    bob_tok = signup_response.json()["token"]
    bob_headers = {"Authorization": f"Bearer {bob_tok}"}

    bob_event_response = client.post(
        "/events",
        json={
            "title": "Board Meeting",
            "location": "Bob's Office",
            "description": "Quarterly board meeting",
            "start": "2027-07-01T09:00:00",
            "timezone": "Europe/London",
            "capacity": 10,
        },
        headers=bob_headers,
    )
    assert bob_event_response.status_code == 201, bob_event_response.text
    bob_event = bob_event_response.json()

    alice_delete_response = auth_client.delete(f"/events/{bob_event['id']}")
    assert alice_delete_response.status_code in (403, 404), alice_delete_response.text

    bob_get_response = client.get(f"/events/{bob_event['id']}", headers=bob_headers)
    assert bob_get_response.status_code == 200, bob_get_response.text
    assert bob_get_response.json()["title"] == "Board Meeting"
