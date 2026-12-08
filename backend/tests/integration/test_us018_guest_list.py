"""US-018: View an event's guest list (TC-162, TC-164, TC-166).

AC-050 proves that an owner opening an owned event's guest list sees each guest's name,
email, response, extra guests and answer time, with a total headcount equal to Yes
answers plus their extra guests. AC-051 proves that attempting to view the guest list of
an event one does not own is refused. AC-052 proves that an owned event with no RSVPs
yet shows an empty guest list and a headcount of zero.

The RSVP submission endpoint (POST /events/{id}/rsvps) gives no way to set the answer
time: it is always stamped at submission. TC-162's seeded answer times (10:05-10:20 on
1 Dec 2026) are therefore set directly in the database after each RSVP is submitted
through the API, the same way `test_us011_my_events_list.py` backdates a start time the
API itself cannot produce -- reflecting the table by a column it must have (`email`) and
one whose name looks like the answer time, rather than assuming a table name.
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


def _add_rsvp(
    client: TestClient,
    event_id: str,
    name: str,
    email: str,
    response: str,
    extra_guests: int = 0,
) -> dict:
    payload = {"name": name, "email": email, "response": response, "extraGuests": extra_guests}
    rsvp_response = client.post(f"/events/{event_id}/rsvps", json=payload)
    assert rsvp_response.status_code == 201, rsvp_response.text
    return rsvp_response.json()


def _set_answered_at(db_session: Session, email: str, answered_at: datetime) -> None:
    """Moves one RSVP's answer time directly in the database.

    The API stamps the answer time at submission and gives no field to set it, so this
    is the only way to seed an exact answer time. The table is found by reflection: the
    one with an `email` column and a column whose name looks like the answer time.
    """
    inspector = inspect(db_session.bind)
    for table_name in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if "email" not in columns:
            continue
        answered_column = next(
            (name for name in columns if "answer" in name.lower()),
            None,
        )
        if answered_column is None:
            continue
        result = db_session.execute(
            text(f"UPDATE {table_name} SET {answered_column} = :answered WHERE email = :email"),
            {"answered": answered_at, "email": email},
        )
        if result.rowcount:
            db_session.commit()
            return
    raise AssertionError(f"No rsvps table with `email` and an answer-time column holds {email!r}.")


def test_tc162_owner_fetches_guest_list_with_full_details_and_correct_headcount(
    client: TestClient, db_session: Session
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Summer BBQ", "2027-06-20T12:00:00")

    _add_rsvp(client, event["id"], "Priya", "priya@example.com", "Yes", extra_guests=2)
    _set_answered_at(db_session, "priya@example.com", datetime(2026, 12, 1, 10, 5, 0))

    _add_rsvp(client, event["id"], "Omar", "omar@example.com", "No", extra_guests=0)
    _set_answered_at(db_session, "omar@example.com", datetime(2026, 12, 1, 10, 10, 0))

    _add_rsvp(client, event["id"], "Sara", "sara@example.com", "Maybe", extra_guests=0)
    _set_answered_at(db_session, "sara@example.com", datetime(2026, 12, 1, 10, 15, 0))

    _add_rsvp(client, event["id"], "Leo", "leo@example.com", "Yes", extra_guests=1)
    _set_answered_at(db_session, "leo@example.com", datetime(2026, 12, 1, 10, 20, 0))

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    body = response.json()
    guests = {guest["email"]: guest for guest in body["guests"]}
    assert len(guests) == 4, body

    priya = guests["priya@example.com"]
    assert priya["name"] == "Priya"
    assert priya["response"] == "Yes"
    assert priya["extraGuests"] == 2
    assert priya["answeredAt"].startswith("2026-12-01T10:05:00")

    omar = guests["omar@example.com"]
    assert omar["name"] == "Omar"
    assert omar["response"] == "No"
    assert omar["extraGuests"] == 0
    assert omar["answeredAt"].startswith("2026-12-01T10:10:00")

    sara = guests["sara@example.com"]
    assert sara["name"] == "Sara"
    assert sara["response"] == "Maybe"
    assert sara["extraGuests"] == 0
    assert sara["answeredAt"].startswith("2026-12-01T10:15:00")

    leo = guests["leo@example.com"]
    assert leo["name"] == "Leo"
    assert leo["response"] == "Yes"
    assert leo["extraGuests"] == 1
    assert leo["answeredAt"].startswith("2026-12-01T10:20:00")

    assert body["headcount"] == 5, body


def test_tc164_non_owner_is_refused_when_calling_another_organisers_guest_list(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Private Launch", "2027-07-01T09:00:00")
    _add_rsvp(client, event["id"], "Guest One", "g1@example.com", "Yes", extra_guests=1)

    nina_tok = _sign_up_and_in(client, "nina@example.com")

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(nina_tok))

    assert response.status_code == 404, response.text
    body = response.json()
    assert "g1@example.com" not in str(body)
    assert "guests" not in body


def test_tc166_owner_fetches_guest_list_for_an_event_with_no_rsvps(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Empty Mixer", "2027-08-10T18:00:00")

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["guests"] == []
    assert body["headcount"] == 0
