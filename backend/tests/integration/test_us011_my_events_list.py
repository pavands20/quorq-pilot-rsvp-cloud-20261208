"""US-011: My events list (TC-128, TC-130, TC-132, TC-134).

AC-030 proves that GET /events returns only the signed-in organiser's own events, each
with its date, title and Yes/No/Maybe counts, and that a request with no valid session is
refused. AC-031 proves that upcoming events are listed before past ones. AC-032 proves
that an organiser with no events sees an empty list.

The API refuses to create an event whose start is not in the future (AC-016 of US-006),
so a past event for these cases is made the only other way the kit allows: created
through the API with a start in the future, then its start is moved into the past
directly in the database, the way `tests/integration/test_auth.py` moves a session's
activity timestamp when the API gives no route to do it. The row is matched by its
title (a plain text column), never by its id, so no assumption is made about the id
column's database type.

`today's date is 2026-12-08` (the sandbox clock) is why 10 and 15 December 2026 are
upcoming and 1 November 2026 is already past.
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
    event for ordering tests. The row is found by title: the events table is whichever
    table has a `title` column and a column whose name contains `start` (but not
    `created`), following the same reflect-by-trait approach `test_auth.py` uses for
    data the API does not expose.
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


def test_tc128_list_shows_only_own_events_with_date_title_and_rsvp_counts(
    client: TestClient, db_session: Session
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")

    standup = _create_event(client, alice_tok, "Team Standup", "2026-12-10T10:00:00")
    for name, email, answer in (
        ("Guest One", "g1@example.com", "Yes"),
        ("Guest Two", "g2@example.com", "Yes"),
        ("Guest Three", "g3@example.com", "Yes"),
        ("Guest Four", "g4@example.com", "No"),
        ("Guest Five", "g5@example.com", "Maybe"),
        ("Guest Six", "g6@example.com", "Maybe"),
    ):
        _add_rsvp(client, standup["id"], name, email, answer)

    book_club = _create_event(client, alice_tok, "Book Club", "2026-12-11T18:00:00")
    for name, email, answer in (
        ("Guest Seven", "g7@example.com", "Yes"),
        ("Guest Eight", "g8@example.com", "Yes"),
        ("Guest Nine", "g9@example.com", "Yes"),
        ("Guest Ten", "g10@example.com", "Yes"),
        ("Guest Eleven", "g11@example.com", "Yes"),
        ("Guest Twelve", "g12@example.com", "Maybe"),
    ):
        _add_rsvp(client, book_club["id"], name, email, answer)
    _backdate_event(db_session, "Book Club", datetime(2026, 11, 1, 18, 0, 0))

    bob_tok = _sign_up_and_in(client, "bob@example.com")
    _create_event(client, bob_tok, "Board Meeting", "2026-12-15T09:00:00")

    response = client.get("/events", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    events = response.json()
    assert len(events) == 2, events
    titles = [event["title"] for event in events]
    assert titles == ["Team Standup", "Book Club"]

    first, second = events
    assert first["id"] == standup["id"]
    assert first["yesCount"] == 3
    assert first["noCount"] == 1
    assert first["maybeCount"] == 2
    assert first.get("start")

    assert second["id"] == book_club["id"]
    assert second["yesCount"] == 5
    assert second["noCount"] == 0
    assert second["maybeCount"] == 1
    assert second.get("start")

    assert not any(event["title"] == "Board Meeting" for event in events)


def test_tc130_events_list_refuses_a_request_with_no_valid_session(client: TestClient) -> None:
    response = client.get("/events")

    assert response.status_code == 401, response.text
    assert not isinstance(response.json(), list)


def test_tc132_events_list_orders_upcoming_before_past(
    client: TestClient, db_session: Session
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")

    standup = _create_event(client, alice_tok, "Team Standup", "2026-12-10T10:00:00")
    _add_rsvp(client, standup["id"], "Guest One", "g1@example.com", "Yes")
    _add_rsvp(client, standup["id"], "Guest Two", "g2@example.com", "No")
    _add_rsvp(client, standup["id"], "Guest Three", "g3@example.com", "Maybe")

    book_club = _create_event(client, alice_tok, "Book Club", "2026-12-11T18:00:00")
    _add_rsvp(client, book_club["id"], "Guest Four", "g4@example.com", "Yes")
    _add_rsvp(client, book_club["id"], "Guest Five", "g5@example.com", "Yes")
    _backdate_event(db_session, "Book Club", datetime(2026, 11, 1, 18, 0, 0))

    response = client.get("/events", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    events = response.json()
    assert len(events) == 2, events

    first, second = events
    assert first["id"] == standup["id"]
    assert first["title"] == "Team Standup"
    assert first["yesCount"] == 1
    assert first["noCount"] == 1
    assert first["maybeCount"] == 1

    assert second["id"] == book_club["id"]
    assert second["title"] == "Book Club"
    assert second["yesCount"] == 2
    assert second["noCount"] == 0
    assert second["maybeCount"] == 0


def test_tc134_events_list_is_empty_for_an_organiser_with_no_events(client: TestClient) -> None:
    carol_tok = _sign_up_and_in(client, "carol@example.com")

    response = client.get("/events", headers=_headers(carol_tok))

    assert response.status_code == 200, response.text
    assert response.json() == []
