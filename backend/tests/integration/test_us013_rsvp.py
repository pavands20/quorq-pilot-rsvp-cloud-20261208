"""US-013: Submit an RSVP (TC-136, TC-138, TC-139, TC-142, TC-144, TC-145).

AC-036 proves a well-formed RSVP (name, valid email, a response of Yes, No or Maybe, and
for Yes, 0-5 extra guests) is recorded with a time of answer. AC-037 proves an empty name
or an invalid email format is refused with a clear field-level message and nothing is
stored. AC-038 proves that for No or Maybe, any extra-guests value submitted is ignored
and stored as zero. AC-039 proves that for Yes, an extra-guests value outside 0-5 is
refused with a clear range message.
"""

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Summer Picnic",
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


def test_tc136_valid_yes_rsvp_with_extra_guests_is_recorded(auth_client: TestClient) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    assert public_event["title"] == "Summer Picnic"
    assert public_event["rsvpOpen"] is True

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice Chen",
            "email": "alice.chen@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )

    assert rsvp_response.status_code == 201, rsvp_response.text
    rsvp = rsvp_response.json()
    assert rsvp["response"] == "Yes"
    assert rsvp["extraGuests"] == 2
    assert rsvp["answeredAt"]

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    guests = list_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "alice.chen@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 2
    assert stored["answeredAt"]


def test_tc138_rsvp_with_empty_name_is_rejected(auth_client: TestClient) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "",
            "email": "carol.ng@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )

    assert rsvp_response.status_code == 422, rsvp_response.text
    body = str(rsvp_response.json()).lower()
    assert "name" in body

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    emails = {r["email"] for r in list_response.json()["guests"]}
    assert "carol.ng@example.com" not in emails


def test_tc139_rsvp_with_invalid_email_format_is_rejected(auth_client: TestClient) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Dana Lee",
            "email": "dana.lee-at-example.com",
            "response": "Maybe",
            "extraGuests": 0,
        },
    )

    assert rsvp_response.status_code == 422, rsvp_response.text
    body = str(rsvp_response.json()).lower()
    assert "email" in body

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    names = {r["name"] for r in list_response.json()["guests"]}
    assert "Dana Lee" not in names


def test_tc142_extra_guests_ignored_and_zeroed_for_a_no_response(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Grace Kim",
            "email": "grace.kim@example.com",
            "response": "No",
            "extraGuests": 4,
        },
    )

    assert rsvp_response.status_code == 201, rsvp_response.text
    rsvp = rsvp_response.json()
    assert rsvp["response"] == "No"
    assert rsvp["extraGuests"] == 0

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    guests = list_response.json()["guests"]
    matching = [r for r in guests if r["name"] == "Grace Kim"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "No"
    assert stored["extraGuests"] == 0


def test_tc144_yes_rsvp_with_extra_guests_above_5_is_rejected(auth_client: TestClient) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Ivy Nguyen",
            "email": "ivy.nguyen@example.com",
            "response": "Yes",
            "extraGuests": 6,
        },
    )

    assert rsvp_response.status_code == 422, rsvp_response.text
    body = str(rsvp_response.json()).lower()
    assert "0" in body and "5" in body

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    names = {r["name"] for r in list_response.json()["guests"]}
    assert "Ivy Nguyen" not in names


def test_tc145_yes_rsvp_with_negative_extra_guests_is_rejected(auth_client: TestClient) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Jack Lin",
            "email": "jack.lin@example.com",
            "response": "Yes",
            "extraGuests": -1,
        },
    )

    assert rsvp_response.status_code == 422, rsvp_response.text
    body = str(rsvp_response.json()).lower()
    assert "0" in body and "5" in body

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    names = {r["name"] for r in list_response.json()["guests"]}
    assert "Jack Lin" not in names
