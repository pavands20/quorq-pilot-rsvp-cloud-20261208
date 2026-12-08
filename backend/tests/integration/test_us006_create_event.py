"""US-006: Create an event (TC-086, TC-087, TC-089, TC-091, TC-093, TC-094, TC-096, TC-097).

AC-014 through AC-018 prove that POST /events creates an event for a valid submission,
assigning it a unique hard-to-guess public link and an owner, and refuses an invalid one
with a clear message for the field at fault: a missing required field (AC-015), a start
time that is not in the future in the chosen timezone (AC-016), a capacity outside 1-1000
or not a whole number (AC-017), or a title, location or description over its character
limit (AC-018).

`today's date is 2026-12-08` (the sandbox clock) is why TC-091's start time, 1 December
2026, is in the past and every other case's start time, in late December 2026, is in the
future.
"""

from fastapi.testclient import TestClient

VALID_START = "2026-12-20T10:00:00"
VALID_TIMEZONE = "Europe/London"


def _base_payload() -> dict:
    return {
        "title": "Workshop",
        "location": "Hall",
        "start": VALID_START,
        "timezone": VALID_TIMEZONE,
    }


def test_tc086_create_event_with_all_fields_succeeds(auth_client: TestClient) -> None:
    payload = {
        "title": "Annual Tech Meetup",
        "location": "123 Main St, Springfield",
        "start": "2026-12-20T18:00:00",
        "timezone": "Europe/London",
        "description": "A yearly meetup for tech enthusiasts.",
        "capacity": 150,
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 201, response.text
    event = response.json()
    assert event["title"] == "Annual Tech Meetup"
    link_token = event.get("linkToken")
    assert link_token, f"no unique public link token in {event}"
    assert link_token != event.get("id")

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    events = list_response.json()
    assert any(e["id"] == event["id"] for e in events), "the new event is not owned by its creator"

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    assert public_event["title"] == "Annual Tech Meetup"
    assert public_event["location"] == "123 Main St, Springfield"


def test_tc087_create_event_with_only_required_fields_succeeds(auth_client: TestClient) -> None:
    payload = {
        "title": "Book Club",
        "location": "Library Hall",
        "start": "2026-12-25T10:00:00",
        "timezone": "America/New_York",
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 201, response.text
    event = response.json()
    assert not event.get("description")
    assert event.get("capacity") in (None, 0, "")

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    events = list_response.json()
    assert any(e["id"] == event["id"] for e in events)


def test_tc089_create_event_fails_when_a_required_field_is_missing(auth_client: TestClient) -> None:
    missing_title = {**_base_payload(), "title": ""}
    response = auth_client.post("/events", json=missing_title)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "title" in message
    assert "required" in message

    missing_location = {**_base_payload(), "location": ""}
    response = auth_client.post("/events", json=missing_location)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "location" in message
    assert "required" in message

    missing_start = {**_base_payload(), "start": ""}
    response = auth_client.post("/events", json=missing_start)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "start" in message or "date" in message
    assert "required" in message

    missing_timezone = {**_base_payload(), "timezone": ""}
    response = auth_client.post("/events", json=missing_timezone)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "timezone" in message
    assert "required" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Workshop" not in titles


def test_tc091_create_event_fails_when_start_time_is_not_in_the_future(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Past Event",
        "location": "Hall",
        "start": "2026-12-01T09:00:00",
        "timezone": "Europe/London",
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "future" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Past Event" not in titles


def test_tc093_create_event_fails_for_invalid_capacity_values(auth_client: TestClient) -> None:
    for bad_capacity in (0, 1001, 2.5, "ten"):
        payload = {**_base_payload(), "capacity": bad_capacity}

        response = auth_client.post("/events", json=payload)

        assert response.status_code == 400, response.text
        message = str(response.json()).lower()
        assert "capacity" in message
        assert "1" in message and "1000" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Workshop" not in titles


def test_tc094_create_event_succeeds_at_capacity_boundaries_1_and_1000(
    auth_client: TestClient,
) -> None:
    small_payload = {**_base_payload(), "title": "Small Gathering", "capacity": 1}
    small_response = auth_client.post("/events", json=small_payload)
    assert small_response.status_code == 201, small_response.text
    assert small_response.json()["capacity"] == 1

    big_payload = {**_base_payload(), "title": "Big Gathering", "capacity": 1000}
    big_response = auth_client.post("/events", json=big_payload)
    assert big_response.status_code == 201, big_response.text
    assert big_response.json()["capacity"] == 1000

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Small Gathering" in titles
    assert "Big Gathering" in titles


def test_tc096_create_event_fails_when_fields_exceed_their_limits(auth_client: TestClient) -> None:
    long_title = {**_base_payload(), "title": "A" * 121}
    response = auth_client.post("/events", json=long_title)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "title" in message
    assert "120" in message

    long_location = {**_base_payload(), "location": "B" * 201}
    response = auth_client.post("/events", json=long_location)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "location" in message
    assert "200" in message

    long_description = {**_base_payload(), "description": "C" * 2001}
    response = auth_client.post("/events", json=long_description)
    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "description" in message
    assert "2000" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Workshop" not in titles
    assert "A" * 121 not in titles


def test_tc097_create_event_succeeds_at_the_exact_character_limits(
    auth_client: TestClient,
) -> None:
    payload = {
        **_base_payload(),
        "title": "A" * 120,
        "location": "B" * 200,
        "description": "C" * 2000,
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 201, response.text
    event = response.json()
    assert event["title"] == "A" * 120
    assert event["location"] == "B" * 200
    assert event["description"] == "C" * 2000

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    assert any(e["id"] == event["id"] for e in list_response.json())
