"""US-023: Responsive web app usable at 360px (TC-201, TC-202, TC-207, TC-208).

AC-062 and AC-063 are about layout, not the API, but a usable 360px page or form can only
be as good as the data its endpoints supply. These tests confirm the endpoints behind the
public event page, the RSVP form, the My Events page and the Event Form return everything
those screens need, which is a precondition for a usable responsive layout.
"""

import secrets
from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session


def _sign_up_and_in(client: TestClient, email: str) -> str:
    """Signs up a fresh organiser through the API and returns their session token."""
    pw = secrets.token_urlsafe(16)
    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201), signup_response.text

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200, signin_response.text
    tok = signin_response.json()["token"]
    assert tok
    return tok


def _headers(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def _create_event(
    client: TestClient, tok: str, title: str, start: str, **overrides: object
) -> dict:
    payload = {
        "title": title,
        "location": "Main Hall",
        "start": start,
        "timezone": "Europe/London",
    }
    payload.update(overrides)
    response = client.post("/events", json=payload, headers=_headers(tok))
    assert response.status_code == 201, response.text
    return response.json()


def _add_rsvp(client: TestClient, event_id: str, name: str, email: str, response: str) -> None:
    payload = {"name": name, "email": email, "response": response}
    rsvp_response = client.post(f"/events/{event_id}/rsvps", json=payload)
    assert rsvp_response.status_code == 201, rsvp_response.text


def _backdate_event(db_session: Session, title: str, past_start: datetime) -> None:
    """Moves an already-created event's start into the past, directly in the database.

    The API refuses a past start on creation, so this is the only way to get a past
    event for ordering tests, the way `test_us011_my_events_list.py` does for the same
    endpoint.
    """
    inspector = inspect(db_session.bind)
    for table_name in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if "title" not in columns:
            continue
        start_column = next(
            (name for name in columns if "start" in name.lower() and "created" not in name.lower()),
            None,
        )
        if start_column is None:
            continue
        result = db_session.execute(
            text(f"UPDATE {table_name} SET {start_column} = :past WHERE title = :title"),
            {"past": past_start, "title": title},
        )
        if result.rowcount:
            db_session.commit()
            return
    raise AssertionError(
        f"No events table with a `title` and a `start`-like column holds {title!r}."
    )


def test_tc201_public_event_data_includes_all_content_fields_needed_for_the_page(
    auth_client: TestClient,
) -> None:
    payload = {
        "title": "Community Picnic",
        "location": "Greenfield Park",
        "description": "An afternoon picnic for the whole community.",
        "start": "2027-07-18T13:00:00",
        "timezone": "Europe/London",
        "capacity": 80,
    }
    create_response = auth_client.post("/events", json=payload)
    assert create_response.status_code == 201, create_response.text
    event = create_response.json()
    link_token = event["linkToken"]

    response = auth_client.get(f"/public/events/{link_token}")

    assert response.status_code == 200, response.text
    public_event = response.json()
    assert public_event["title"] == "Community Picnic"
    assert public_event["start"].startswith("2027-07-18T13:00:00")
    assert public_event.get("timezone") == "Europe/London"
    assert public_event["location"] == "Greenfield Park"
    assert public_event["description"] == "An afternoon picnic for the whole community."
    assert public_event.get("rsvpOpen") is True


def test_tc202_rsvp_submission_succeeds_with_valid_data(auth_client: TestClient) -> None:
    create_response = auth_client.post(
        "/events",
        json={
            "title": "Community Picnic",
            "location": "Greenfield Park",
            "description": "An afternoon picnic for the whole community.",
            "start": "2027-07-18T13:00:00",
            "timezone": "Europe/London",
            "capacity": 50,
        },
    )
    assert create_response.status_code == 201, create_response.text
    event = create_response.json()
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Eli",
            "email": "eli@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )

    assert rsvp_response.status_code in (200, 201), rsvp_response.text
    rsvp = rsvp_response.json()
    assert rsvp["response"] == "Yes"
    assert rsvp["extraGuests"] == 1

    list_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert list_response.status_code == 200, list_response.text
    guests = list_response.json()["guests"]
    matching = [g for g in guests if g["email"] == "eli@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 1


def test_tc207_events_list_data_supports_the_my_events_page(
    client: TestClient, db_session: Session
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")

    upcoming = _create_event(client, priya_tok, "Team Standup", "2026-12-15T10:00:00")
    _add_rsvp(client, upcoming["id"], "Guest One", "g1@example.com", "Yes")
    _add_rsvp(client, upcoming["id"], "Guest Two", "g2@example.com", "No")
    _add_rsvp(client, upcoming["id"], "Guest Three", "g3@example.com", "Maybe")

    past = _create_event(client, priya_tok, "Old Book Club", "2026-12-20T18:00:00")
    _add_rsvp(client, past["id"], "Guest Four", "g4@example.com", "Yes")
    _backdate_event(db_session, "Old Book Club", datetime(2026, 11, 1, 18, 0, 0))

    other_tok = _sign_up_and_in(client, "dana@example.com")
    _create_event(client, other_tok, "Board Meeting", "2026-12-18T09:00:00")

    events_response = client.get("/events", headers=_headers(priya_tok))

    assert events_response.status_code == 200, events_response.text
    events = events_response.json()
    titles = [event["title"] for event in events]
    assert "Board Meeting" not in titles
    assert titles == ["Team Standup", "Old Book Club"]

    first, second = events
    assert first["id"] == upcoming["id"]
    assert first.get("start") or first.get("date")
    assert first["yesCount"] == 1
    assert first["noCount"] == 1
    assert first["maybeCount"] == 1

    assert second["id"] == past["id"]
    assert second.get("start") or second.get("date")
    assert second["yesCount"] == 1
    assert second["noCount"] == 0
    assert second["maybeCount"] == 0


def test_tc208_event_creation_succeeds_with_valid_data_from_the_form(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")

    response = client.post(
        "/events",
        json={
            "title": "API Verified Event",
            "location": "Main Hall",
            "start": "2027-06-25T09:00:00",
            "timezone": "Europe/London",
            "capacity": 30,
        },
        headers=_headers(priya_tok),
    )

    assert response.status_code == 201, response.text
    event = response.json()
    assert event["title"] == "API Verified Event"
    assert event["location"] == "Main Hall"
    assert event["start"].startswith("2027-06-25T09:00:00")
    assert event.get("timezone") == "Europe/London"
    assert event.get("capacity") == 30
    link_token = event.get("linkToken")
    assert link_token, f"no unique public link in {event}"

    list_response = client.get("/events", headers=_headers(priya_tok))
    assert list_response.status_code == 200, list_response.text
    assert any(e["id"] == event["id"] for e in list_response.json())
