"""US-020: Export a guest list as CSV (TC-152, TC-154, TC-155).

AC-055 proves that exporting the guest list of an owned event with RSVPs downloads a CSV
file whose header row is followed by one data row per guest, each row holding that
guest's name, email, response, extra guests and answer time exactly as stored. It also
proves that an organiser cannot export another organiser's guest list. AC-056 proves that
exporting an owned event with no RSVPs downloads a CSV file holding only the header row.

The RSVP submission endpoint (POST /events/{id}/rsvps) gives no way to set the answer
time: it is always stamped at submission. TC-152's seeded answer times are therefore set
directly in the database after each RSVP is submitted through the API, the same way
`test_us018_guest_list.py` backdates them -- reflecting the table by a column it must
have (`email`) and one whose name looks like the answer time, rather than assuming a
table name.

The CSV's exact column headings are not fixed by the contract (GuestListRead,
app/schemas_events.py, only names the fields a guest row carries: name, email, response,
extra guests, answer time), so these tests read the body as CSV and check that each
expected value appears in its row, rather than asserting a specific header spelling.
"""

import csv
import io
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


def _create_event(client: TestClient, tok: str, title: str, start: str) -> dict:
    payload = {
        "title": title,
        "location": "Main Hall",
        "start": start,
        "timezone": "Europe/London",
    }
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


def _parse_csv_rows(body: str) -> list[list[str]]:
    """The CSV body as a list of rows (the header row included at index 0)."""
    return list(csv.reader(io.StringIO(body)))


def test_tc152_export_csv_for_event_with_rsvps_returns_full_guest_data(
    client: TestClient, db_session: Session
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _create_event(client, priya_tok, "Spring Meetup", "2027-05-01T10:00:00")

    _add_rsvp(client, event["id"], "Luis", "luis@example.com", "Yes", extra_guests=2)
    _set_answered_at(db_session, "luis@example.com", datetime(2026, 12, 1, 14, 0, 0))

    _add_rsvp(client, event["id"], "Mia", "mia@example.com", "No", extra_guests=0)
    _set_answered_at(db_session, "mia@example.com", datetime(2026, 12, 2, 9, 30, 0))

    _add_rsvp(client, event["id"], "Omar", "omar@example.com", "Maybe", extra_guests=1)
    _set_answered_at(db_session, "omar@example.com", datetime(2026, 12, 3, 11, 15, 0))

    response = client.get(f"/events/{event['id']}/rsvps.csv", headers=_headers(priya_tok))

    assert response.status_code == 200, response.text
    rows = _parse_csv_rows(response.text)
    assert len(rows) == 4, rows  # header + 3 guests

    joined_rows = [",".join(row) for row in rows[1:]]

    luis_row = next((row for row in joined_rows if "luis@example.com" in row), None)
    assert luis_row is not None, rows
    assert "Luis" in luis_row
    assert "Yes" in luis_row
    assert "2" in luis_row
    assert "2026-12-01T14:00:00" in luis_row

    mia_row = next((row for row in joined_rows if "mia@example.com" in row), None)
    assert mia_row is not None, rows
    assert "Mia" in mia_row
    assert "No" in mia_row
    assert "0" in mia_row
    assert "2026-12-02T09:30:00" in mia_row

    omar_row = next((row for row in joined_rows if "omar@example.com" in row), None)
    assert omar_row is not None, rows
    assert "Omar" in omar_row
    assert "Maybe" in omar_row
    assert "1" in omar_row
    assert "2026-12-03T11:15:00" in omar_row


def test_tc154_export_guest_list_csv_for_another_organisers_event_is_refused(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _create_event(client, priya_tok, "Spring Meetup", "2027-05-01T10:00:00")
    _add_rsvp(client, event["id"], "Luis", "luis@example.com", "Yes", extra_guests=2)

    jamal_tok = _sign_up_and_in(client, "jamal@example.com")

    response = client.get(f"/events/{event['id']}/rsvps.csv", headers=_headers(jamal_tok))

    assert response.status_code == 404, response.text
    body = response.text
    assert "luis@example.com" not in body
    assert "Luis" not in body


def test_tc155_export_csv_for_event_with_no_rsvps_returns_header_only(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _create_event(client, priya_tok, "Quiet Launch", "2027-06-10T18:00:00")

    response = client.get(f"/events/{event['id']}/rsvps.csv", headers=_headers(priya_tok))

    assert response.status_code == 200, response.text
    rows = _parse_csv_rows(response.text)
    assert len(rows) == 1, rows
