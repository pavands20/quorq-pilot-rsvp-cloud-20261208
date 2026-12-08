"""US-012: View public event page (TC-115, TC-117, TC-119, TC-120).

AC-033 proves that a valid event link returns the event's title, date, start time in its
own timezone, location and description, plus whatever the RSVP form needs. AC-034 proves
that the same response never shows attendee names, headcount or guest emails, even when
RSVPs exist for the event. AC-035 proves that a link that matches no event -- including a
deleted event's former link -- gets a clear 'event not found' response with no event
fields, rather than leaking existence or details.
"""

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Riverside Picnic",
        "location": "Riverside Park, Berlin",
        "description": "Bring your own blanket and snacks.",
        "start": "2027-02-14T15:00:00",
        "timezone": "Europe/Berlin",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _add_rsvp(signed_in: TestClient, event_id: str, **overrides: object) -> dict:
    payload = {
        "name": "Alice",
        "email": "alice@example.com",
        "response": "yes",
    }
    payload.update(overrides)
    response = signed_in.post(f"/events/{event_id}/rsvps", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc115_public_event_endpoint_returns_full_event_details(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    response = auth_client.get(f"/public/events/{link_token}")

    assert response.status_code == 200, response.text
    public_event = response.json()
    assert public_event["title"] == "Riverside Picnic"
    assert public_event["start"].startswith("2027-02-14T15:00:00")
    assert public_event["timezone"] == "Europe/Berlin"
    assert public_event["location"] == "Riverside Park, Berlin"
    assert public_event["description"] == "Bring your own blanket and snacks."
    assert public_event.get("rsvpOpen") is True

    # Calling the endpoint again changes nothing about the event.
    second_response = auth_client.get(f"/public/events/{link_token}")
    assert second_response.status_code == 200, second_response.text
    assert second_response.json() == public_event

    owner_get_response = auth_client.get(f"/events/{event['id']}")
    assert owner_get_response.status_code == 200, owner_get_response.text
    assert owner_get_response.json()["title"] == "Riverside Picnic"


def test_tc117_public_endpoint_hides_guest_names_emails_and_headcount(
    auth_client: TestClient,
) -> None:
    event = _create_event(
        auth_client,
        title="Book Club Meetup",
        location="Central Library, Room 2",
        description="Discussing our January pick.",
        start="2027-01-10T18:30:00",
        timezone="America/New_York",
    )
    link_token = event["linkToken"]

    _add_rsvp(
        auth_client,
        event["id"],
        name="Alice",
        email="alice@example.com",
        response="yes",
        extraGuests=1,
    )
    _add_rsvp(auth_client, event["id"], name="Bob", email="bob@example.com", response="no")
    _add_rsvp(auth_client, event["id"], name="Carol", email="carol@example.com", response="maybe")

    response = auth_client.get(f"/public/events/{link_token}")

    assert response.status_code == 200, response.text
    public_event = response.json()
    assert public_event["title"] == "Book Club Meetup"
    assert public_event["location"] == "Central Library, Room 2"
    assert public_event["description"] == "Discussing our January pick."
    assert public_event["start"].startswith("2027-01-10T18:30:00")
    assert public_event["timezone"] == "America/New_York"
    assert public_event.get("rsvpOpen") is True

    allowed_keys = {
        "title",
        "start",
        "timezone",
        "location",
        "description",
        "rsvpOpen",
    }
    assert set(public_event.keys()) <= allowed_keys, f"unexpected fields: {public_event}"

    public_text = str(public_event).lower()
    for leaked in ("alice", "bob", "carol", "@example.com", "headcount", "count"):
        assert leaked not in public_text, f"'{leaked}' leaked in {public_event}"

    # The existing RSVPs are unaffected by the public read.
    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    rsvps = rsvps_response.json()["guests"]
    assert len(rsvps) == 3
    names = {r["name"] for r in rsvps}
    assert names == {"Alice", "Bob", "Carol"}


def test_tc119_unknown_link_token_returns_not_found(client: TestClient) -> None:
    response = client.get("/public/events/pub-doesnotexist000")

    assert response.status_code == 404, response.text
    body = response.json()
    message = str(body).lower()
    assert "not found" in message
    assert "title" not in body
    assert "start" not in body
    assert "location" not in body
    assert "description" not in body


def test_tc120_deleted_events_link_returns_not_found(auth_client: TestClient) -> None:
    event = _create_event(auth_client, title="Spring Fundraiser")
    link_token = event["linkToken"]

    delete_response = auth_client.delete(f"/events/{event['id']}")
    assert delete_response.status_code in (200, 204), delete_response.text

    response = auth_client.get(f"/public/events/{link_token}")

    assert response.status_code == 404, response.text
    body = response.json()
    message = str(body).lower()
    assert "not found" in message
    assert "title" not in body
    assert "start" not in body
    assert "location" not in body
    assert "description" not in body
