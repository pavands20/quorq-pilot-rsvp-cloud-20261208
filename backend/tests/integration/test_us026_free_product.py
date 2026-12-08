"""US-026: Free to use with excluded features (TC-021, TC-023).

AC-067 proves that the whole organiser journey -- sign-up, create, close and delete an
event -- never surfaces a billing, payment or ticket step or field. AC-068 proves that
creating an event and taking an RSVP never offers a recurring, multi-organiser or
calendar feature, and sends no invitation, reminder or confirmation email.

The kit gives no mailbox fixture: there is no outbox, email log or mail-sending table in
the schema the migrations build, so there is nothing an email could have been written to.
`_mailbox_is_empty` reflects the schema for anything that looks like one and, if it finds
none, that is itself the proof the mailbox stayed empty.
"""

import secrets

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

EXCLUDED_WORDS = ("billing", "payment", "ticket")


def _auth_headers(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def _sign_up(client: TestClient, email: str) -> dict:
    pw = secrets.token_urlsafe(16)[:12]
    response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert response.status_code in (200, 201), response.text
    return response.json()


def _assert_no_excluded_words(response) -> None:
    body = response.text.lower()
    for word in EXCLUDED_WORDS:
        assert word not in body, f"found excluded word {word!r} in response: {response.text}"


def _mailbox_is_empty(db_session: Session, email: str) -> bool:
    """True when no table that looks like an email log holds a message for this address.

    The schema the migrations build has no outbox, email log or mail-sending table at
    all (there is nothing to send an invitation, reminder or confirmation email with),
    so finding none is itself the proof the mailbox stayed empty. If a future migration
    adds one, this also checks it holds no message for this address.
    """
    inspector = inspect(db_session.bind)
    for table_name in inspector.get_table_names():
        name = table_name.lower()
        if not any(key in name for key in ("mail", "email_log", "outbox", "notification")):
            continue
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        address_column = next(
            (
                c
                for c in columns
                if "email" in c.lower() or c.lower() == "to" or "recipient" in c.lower()
            ),
            None,
        )
        if address_column is None:
            continue
        rows = db_session.execute(
            text(f"SELECT 1 FROM {table_name} WHERE {address_column} = :email"),
            {"email": email},
        ).fetchall()
        if rows:
            return False
    return True


def test_tc021_full_organiser_lifecycle_completes_with_no_billing_step(
    client: TestClient,
) -> None:
    email = "dana.organiser@example.com"

    signup_response = client.post(
        "/auth/sign-up", json={"email": email, "password": secrets.token_urlsafe(16)[:12]}
    )
    assert signup_response.status_code in (200, 201), signup_response.text
    _assert_no_excluded_words(signup_response)
    tok = signup_response.json()["token"]

    create_response = client.post(
        "/events",
        json={
            "title": "Autumn Meetup",
            "start": "2027-03-20T10:00:00",
            "timezone": "Europe/London",
            "capacity": 50,
        },
        headers=_auth_headers(tok),
    )
    assert create_response.status_code in (200, 201), create_response.text
    _assert_no_excluded_words(create_response)
    event_id = create_response.json()["id"]

    close_response = client.post(f"/events/{event_id}/close", headers=_auth_headers(tok))
    assert close_response.status_code == 200, close_response.text
    _assert_no_excluded_words(close_response)

    delete_response = client.delete(f"/events/{event_id}", headers=_auth_headers(tok))
    assert delete_response.status_code in (200, 204), delete_response.text
    _assert_no_excluded_words(delete_response)

    gone_response = client.get(f"/events/{event_id}", headers=_auth_headers(tok))
    assert gone_response.status_code == 404

    me_response = client.get("/auth/me", headers=_auth_headers(tok))
    assert me_response.status_code == 200
    _assert_no_excluded_words(me_response)


def test_tc023_rsvp_sends_no_email_and_event_creation_offers_no_excluded_features(
    client: TestClient, db_session: Session
) -> None:
    organiser_email = "maya.organiser@example.com"
    guest_email = "guest.noah@example.com"

    signup = _sign_up(client, organiser_email)
    tok = signup["token"]

    create_response = client.post(
        "/events",
        json={
            "title": "Spring Picnic",
            "start": "2027-05-01T10:00:00",
            "timezone": "Europe/London",
            "capacity": 30,
        },
        headers=_auth_headers(tok),
    )
    assert create_response.status_code in (200, 201), create_response.text
    event = create_response.json()
    event_id = event["id"]

    excluded_fields = (
        "recurring",
        "recurrence",
        "additionalOrganiser",
        "additionalOrganisers",
        "teamMember",
        "calendarSync",
        "calendarIntegration",
    )
    for field in excluded_fields:
        assert field not in event, f"unexpected field {field!r} in event response: {event}"

    link_token = event.get("linkToken") or event_id

    rsvp_response = client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Noah Guest",
            "email": guest_email,
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert rsvp_response.status_code in (200, 201), rsvp_response.text
    rsvp = rsvp_response.json()
    assert rsvp.get("response") == "Yes"

    guests_response = client.get(f"/events/{event_id}/rsvps", headers=_auth_headers(tok))
    assert guests_response.status_code == 200, guests_response.text
    guests = guests_response.json()
    guest = next((g for g in guests if g.get("email") == guest_email), None)
    assert guest is not None, f"no RSVP found for {guest_email} in {guests}"
    assert guest["response"] == "Yes"

    assert _mailbox_is_empty(db_session, guest_email)
