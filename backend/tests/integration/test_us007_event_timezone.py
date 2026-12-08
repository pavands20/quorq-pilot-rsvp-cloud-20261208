"""US-007: Per-event timezone for display and validation (TC-099, TC-100, TC-101,
TC-104, TC-105, TC-106, TC-107).

AC-019 proves that the date and start time chosen for an event, in the timezone chosen
for it, is what the public event page shows, and that an unrecognised timezone value is
refused. AC-020 proves that the future-start check (at creation) and the auto-close
checks (reopening RSVPs for an organiser, and a guest's RSVP) are evaluated against the
event's own chosen timezone rather than, say, UTC or the server's local time.

`today's date is 2026-12-08` (the sandbox clock) is why TC-104's start, 9 Dec 2026 08:00
Asia/Tokyo, is in the future and TC-105's start, 7 Dec 2026 09:00 America/Los_Angeles, is
already past (test_us006_create_event.py relies on the same fact).

TC-106 and TC-107 need an event whose chosen-timezone start time has already passed, but
POST /events and PUT /events/{id} both refuse a start that is not in the future, in any
timezone, so such an event cannot be made by calling them with a date already in the
past. Each of those two tests instead creates its event a few seconds in the future (in
the chosen timezone) and waits for that moment to pass, so the start time is genuinely,
unmistakably past in that timezone by the time the check under test runs.
"""

import time
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient


def _soon_local(timezone: str, seconds: int = 3) -> str:
    """A naive local date-time string, in `timezone`, `seconds` from now."""
    moment = (datetime.now(UTC) + timedelta(seconds=seconds)).astimezone(ZoneInfo(timezone))
    return moment.strftime("%Y-%m-%dT%H:%M:%S")


def test_tc099_public_page_shows_date_and_time_in_the_events_chosen_timezone(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Annual Meetup",
        "location": "Main Hall",
        "description": "Yearly gathering",
        "start": "2027-01-10T18:00:00",
        "timezone": "America/Los_Angeles",
        "capacity": 50,
    }

    create = auth_client.post("/events", json=payload)

    assert create.status_code == 201, create.text
    event = create.json()
    link_token = event["linkToken"]
    assert link_token

    public = auth_client.get(f"/public/events/{link_token}")

    assert public.status_code == 200, public.text
    public_event = public.json()
    assert public_event["start"].startswith("2027-01-10T18:00:00")
    assert public_event["timezone"] == "America/Los_Angeles"


def test_tc100_editing_the_events_timezone_updates_what_the_public_page_shows(
    auth_client: TestClient,
) -> None:
    create_payload = {
        "title": "Annual Meetup",
        "location": "Main Hall",
        "description": "Yearly gathering",
        "start": "2027-01-10T18:00:00",
        "timezone": "America/Los_Angeles",
        "capacity": 50,
    }
    create = auth_client.post("/events", json=create_payload)
    assert create.status_code == 201, create.text
    event = create.json()

    update_payload = {
        "timezone": "Europe/London",
        "start": "2027-02-15T09:30:00",
    }
    update = auth_client.put(f"/events/{event['id']}", json=update_payload)

    assert update.status_code == 200, update.text
    assert update.json()["timezone"] == "Europe/London"

    public = auth_client.get(f"/public/events/{event['linkToken']}")

    assert public.status_code == 200, public.text
    public_event = public.json()
    assert public_event["start"].startswith("2027-02-15T09:30:00")
    assert public_event["timezone"] == "Europe/London"


def test_tc101_event_creation_rejects_an_unrecognised_timezone_value(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Invalid TZ Event",
        "location": "Hall",
        "description": "Test",
        "start": "2027-03-01T10:00:00",
        "timezone": "Mars/OlympusMons",
        "capacity": 10,
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "timezone" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Invalid TZ Event" not in titles


def test_tc104_event_with_a_future_start_time_in_its_own_timezone_is_created(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Tokyo Summit",
        "location": "Tokyo Hall",
        "description": "Summit",
        "start": "2026-12-09T08:00:00",
        "timezone": "Asia/Tokyo",
        "capacity": 30,
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 201, response.text
    event = response.json()
    assert event["title"] == "Tokyo Summit"
    assert event["timezone"] == "Asia/Tokyo"
    assert event.get("linkToken")


def test_tc105_event_with_a_start_time_already_past_in_its_own_timezone_is_rejected(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Late Event",
        "location": "LA Hall",
        "description": "Talk",
        "start": "2026-12-07T09:00:00",
        "timezone": "America/Los_Angeles",
        "capacity": 10,
    }

    response = auth_client.post("/events", json=payload)

    assert response.status_code == 400, response.text
    message = str(response.json()).lower()
    assert "future" in message

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    titles = [e.get("title") for e in list_response.json()]
    assert "Late Event" not in titles


def test_tc106_reopening_rsvps_is_refused_once_the_event_has_started_in_its_own_timezone(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Workshop Berlin",
        "location": "Berlin Hall",
        "description": "Workshop",
        "start": _soon_local("Europe/Berlin"),
        "timezone": "Europe/Berlin",
        "capacity": 20,
    }
    create = auth_client.post("/events", json=payload)
    assert create.status_code == 201, create.text
    event = create.json()

    close = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": True})
    assert close.status_code == 200, close.text
    assert close.json()["rsvpsClosed"] is True

    time.sleep(4)  # let the event's Europe/Berlin start time pass

    reopen = auth_client.post(f"/events/{event['id']}/close", json={"rsvpsClosed": False})

    assert reopen.status_code == 400, reopen.text
    message = str(reopen.json()).lower()
    assert "start" in message
    assert "passed" in message or "already" in message or "started" in message

    get_response = auth_client.get(f"/events/{event['id']}")
    assert get_response.status_code == 200, get_response.text
    assert get_response.json()["rsvpsClosed"] is True


def test_tc107_guest_rsvp_is_refused_once_the_event_has_started_in_its_own_timezone(
    auth_client: TestClient, client: TestClient
) -> None:
    payload = {
        "title": "Sydney Launch",
        "location": "Sydney Hall",
        "description": "Launch",
        "start": _soon_local("Australia/Sydney"),
        "timezone": "Australia/Sydney",
        "capacity": 20,
    }
    create = auth_client.post("/events", json=payload)
    assert create.status_code == 201, create.text
    event = create.json()
    link_token = event["linkToken"]

    time.sleep(4)  # let the event's Australia/Sydney start time pass

    rsvp_payload = {
        "name": "Liam",
        "email": "liam@example.com",
        "response": "Yes",
        "extraGuests": 0,
    }
    response = client.post(f"/public/events/{link_token}/rsvp", json=rsvp_payload)

    assert response.status_code == 403, response.text
    message = str(response.json()).lower()
    assert "closed" in message
    assert "start" in message or "passed" in message

    rsvps = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps.status_code == 200, rsvps.text
    guests = rsvps.json()["guests"]
    assert not any(guest["email"] == "liam@example.com" for guest in guests)
