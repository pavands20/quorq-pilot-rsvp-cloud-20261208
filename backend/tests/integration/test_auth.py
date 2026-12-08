"""Sign-in, proved on the test database. Part of the scaffold's test kit.

The `auth_client` fixture (tests/conftest.py) signs in the same way, so a failure here
explains a failure in every test that uses it.
"""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.auth import USER_ROLE, ensure_user
from app.seed import seed


def test_a_signed_in_user_reads_their_profile(auth_client: TestClient) -> None:
    response = auth_client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["role"] == USER_ROLE


def test_without_a_token_the_profile_is_refused(client: TestClient) -> None:
    assert client.get("/auth/me").status_code == 401


def _email() -> str:
    """A new address per test: the database may already hold users the app seeded."""
    return f"kit-{uuid4().hex[:12]}@example.com"


def test_a_wrong_password_is_refused(client: TestClient, db_session: Session) -> None:
    email = _email()
    ensure_user(db_session, email=email, password=secrets.token_urlsafe(), role=USER_ROLE)

    response = client.post(
        "/auth/login", json={"email": email, "password": secrets.token_urlsafe()}
    )

    assert response.status_code == 401


def test_the_seed_makes_its_users_once(db_session: Session) -> None:
    settings = {
        "BOOTSTRAP_ADMIN_EMAIL": _email(),
        "BOOTSTRAP_ADMIN_PASSWORD": secrets.token_urlsafe(),
        "SMOKE_TEST_EMAIL": _email(),
        "SMOKE_TEST_PASSWORD": secrets.token_urlsafe(),
    }

    assert seed(db_session, settings) == 2
    assert seed(db_session, settings) == 0


# US-001.5: Sign-up integration tests (TC-007, TC-009, TC-010, TC-012, TC-014)


def test_tc007_sign_up_with_valid_email_and_password_creates_account_and_signs_in(
    client: TestClient,
) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})

    assert signup_response.status_code in (200, 201)
    tok = signup_response.json()["token"]

    me_response = client.get("/me", headers={"Authorization": f"Bearer {tok}"})

    assert me_response.status_code == 200
    assert me_response.json()["email"] == email


def test_tc009_password_never_exposed_and_sign_in_works_after_sign_up(
    client: TestClient,
) -> None:
    email = "carol@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})

    assert signup_response.status_code in (200, 201)
    assert pw not in signup_response.text

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})

    assert signin_response.status_code == 200
    assert signin_response.json().get("token")


def test_tc010_sign_up_refused_when_password_is_too_short(client: TestClient) -> None:
    email = "frank@example.com"
    pw = secrets.token_urlsafe(16)[:7]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})

    assert signup_response.status_code in (400, 422)
    message = str(signup_response.json()).lower()
    assert "8" in message
    assert "character" in message
    assert "password" in message

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})

    assert signin_response.status_code == 401


def test_tc012_sign_up_refused_when_email_already_registered(client: TestClient) -> None:
    email = "bob@example.com"
    first_pw = secrets.token_urlsafe(16)[:9]
    second_pw = secrets.token_urlsafe(16)[:12]

    first_response = client.post("/auth/sign-up", json={"email": email, "password": first_pw})
    assert first_response.status_code in (200, 201)

    second_response = client.post("/auth/sign-up", json={"email": email, "password": second_pw})

    assert second_response.status_code in (400, 409)
    message = str(second_response.json()).lower()
    assert "already" in message
    assert "registered" in message


def test_tc014_sign_up_refused_when_email_format_is_invalid(client: TestClient) -> None:
    email = "not-an-email"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})

    assert signup_response.status_code in (400, 422)
    message = str(signup_response.json()).lower()
    assert "valid" in message
    assert "email" in message


# US-002.3: Sign-in integration tests (TC-001, TC-003, TC-004)


def test_tc001_sign_in_with_correct_credentials_starts_session(client: TestClient) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})

    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]
    assert tok

    events_response = client.get("/events", headers={"Authorization": f"Bearer {tok}"})

    assert events_response.status_code == 200
    body = events_response.json()
    assert isinstance(body, list)


def test_tc003_sign_in_with_wrong_password_is_refused(client: TestClient) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]
    wrong_pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": wrong_pw})

    assert signin_response.status_code == 401
    message = str(signin_response.json()).lower()
    assert "credential" in message
    assert "incorrect" in message

    events_response = client.get("/events")

    assert events_response.status_code == 401


def test_tc004_sign_in_with_unregistered_email_gives_same_generic_error(
    client: TestClient,
) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]
    wrong_pw = secrets.token_urlsafe(16)[:9]
    unknown_email = "unknown@example.com"
    unknown_pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    wrong_password_response = client.post(
        "/auth/sign-in", json={"email": email, "password": wrong_pw}
    )
    unknown_email_response = client.post(
        "/auth/sign-in", json={"email": unknown_email, "password": unknown_pw}
    )

    assert wrong_password_response.status_code == 401
    assert unknown_email_response.status_code == wrong_password_response.status_code
    assert unknown_email_response.json() == wrong_password_response.json()


# US-003.3: Sign-out and session-rejection integration tests (TC-058, TC-060, TC-062, TC-064)
#
# TC-062 and TC-064 need test setup the API does not expose: removing an account, and
# back-dating a session's stored last-activity timestamp, directly in the database. The
# kit gives no fixture for either, so the helpers below find the right table and column
# by reflecting the schema the app's own migrations build, rather than guessing names.


def _remove_account(db_session: Session, email: str) -> None:
    """Deletes the organiser account with this email, directly in the database."""
    inspector = inspect(db_session.bind)
    for table_name in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if "email" in columns and "role" in columns:
            db_session.execute(
                text(f"DELETE FROM {table_name} WHERE email = :email"), {"email": email}
            )
            db_session.commit()
            return
    raise AssertionError(
        "No table with an `email` and a `role` column was found to remove the account from."
    )


def _expire_session(db_session: Session, tok: str) -> None:
    """Back-dates the stored session's last-activity timestamp well past any lifetime."""
    inspector = inspect(db_session.bind)
    long_ago = datetime.now(UTC) - timedelta(days=1)
    for table_name in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        token_column = next((name for name in columns if "token" in name.lower()), None)
        if token_column is None:
            continue
        activity_column = next(
            (
                name
                for name in columns
                if any(
                    key in name.lower()
                    for key in ("activity", "last_seen", "last_used", "accessed")
                )
            ),
            None,
        )
        if activity_column is None:
            continue
        db_session.execute(
            text(
                f"UPDATE {table_name} SET {activity_column} = :long_ago WHERE {token_column} = :tok"
            ),
            {"long_ago": long_ago, "tok": tok},
        )
        db_session.commit()
        return
    raise AssertionError(
        "No session table with a token column and an activity timestamp column was found."
    )


def test_tc058_sign_out_revokes_the_current_session(client: TestClient) -> None:
    email = "maria@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    signout_response = client.post("/auth/sign-out", headers={"Authorization": f"Bearer {tok}"})
    assert signout_response.status_code == 200

    me_response = client.get("/me", headers={"Authorization": f"Bearer {tok}"})
    assert me_response.status_code == 401


def test_tc060_signed_out_session_cannot_list_events(client: TestClient) -> None:
    email = "maria@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    signout_response = client.post("/auth/sign-out", headers={"Authorization": f"Bearer {tok}"})
    assert signout_response.status_code == 200

    events_response = client.get("/events", headers={"Authorization": f"Bearer {tok}"})
    assert events_response.status_code == 401


def test_tc062_session_for_a_removed_account_is_rejected(
    client: TestClient, db_session: Session
) -> None:
    email = "nina@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    _remove_account(db_session, email)

    events_response = client.get("/events", headers={"Authorization": f"Bearer {tok}"})
    assert events_response.status_code == 401


def test_tc064_expired_session_rejected_when_listing_events(
    client: TestClient, db_session: Session
) -> None:
    email = "luis@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    _expire_session(db_session, tok)

    me_response = client.get("/me", headers={"Authorization": f"Bearer {tok}"})
    assert me_response.status_code == 401

    events_response = client.get("/events", headers={"Authorization": f"Bearer {tok}"})
    assert events_response.status_code == 401


# US-004.4: Protected organiser access integration tests
# (TC-025, TC-026, TC-027, TC-028, TC-029, TC-032, TC-033, TC-034, TC-035, TC-036,
#  TC-037, TC-038, TC-039, TC-040, TC-041, TC-042, TC-045)


def _auth_headers(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def _new_organiser(client: TestClient, email: str) -> str:
    """Signs up a fresh organiser account through the API and returns its session token."""
    pw = secrets.token_urlsafe(16)[:9]
    response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert response.status_code in (200, 201), response.text
    return response.json()["token"]


def _create_event(client: TestClient, tok: str, title: str) -> dict:
    payload = {
        "title": title,
        "location": "Main Hall",
        "start": "2027-01-20T10:00:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    response = client.post("/events", json=payload, headers=_auth_headers(tok))
    assert response.status_code in (200, 201), response.text
    return response.json()


def _add_rsvp(
    client: TestClient,
    event_id: str,
    name: str,
    email: str,
    rsvp_response: str,
    extra_guests: int = 0,
) -> dict:
    payload = {
        "name": name,
        "email": email,
        "response": rsvp_response,
        "extraGuests": extra_guests,
    }
    response = client.post(f"/events/{event_id}/rsvps", json=payload)
    assert response.status_code in (200, 201), response.text
    return response.json()


def test_tc025_list_events_refused_without_a_session(client: TestClient) -> None:
    response = client.get("/events")

    assert response.status_code == 401
    assert not isinstance(response.json(), list)


def test_tc026_open_a_single_event_refused_without_a_session(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Alice Launch Party")

    response = client.get(f"/events/{event['id']}")

    assert response.status_code == 401
    assert "Alice Launch Party" not in response.text


def test_tc027_create_event_refused_without_a_session(client: TestClient) -> None:
    payload = {
        "title": "Product Launch",
        "start": "2027-01-20T10:00:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }

    response = client.post("/events", json=payload)

    assert response.status_code == 401


def test_tc028_access_refused_after_signing_out(client: TestClient) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    signout_response = client.post("/auth/sign-out", headers=_auth_headers(tok))
    assert signout_response.status_code == 200

    events_response = client.get("/events", headers=_auth_headers(tok))
    assert events_response.status_code == 401


def test_tc029_session_rejected_when_the_account_has_been_removed(
    client: TestClient, db_session: Session
) -> None:
    email = "carol@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    _remove_account(db_session, email)

    response = client.get("/me", headers=_auth_headers(tok))

    assert response.status_code == 401


def test_tc032_access_refused_after_the_session_has_expired_through_inactivity(
    client: TestClient, db_session: Session
) -> None:
    email = "alice@example.com"
    pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert signin_response.status_code == 200
    tok = signin_response.json()["token"]

    _expire_session(db_session, tok)

    response = client.get("/events", headers=_auth_headers(tok))

    assert response.status_code == 401
    assert not isinstance(response.json(), list)


def test_tc033_edit_event_refused_without_a_session(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Alice Launch Party")

    response = client.put(f"/events/{event['id']}", json={"title": "Changed Title"})

    assert response.status_code == 401

    check_response = client.get(f"/events/{event['id']}", headers=_auth_headers(alice_tok))
    assert check_response.status_code == 200
    assert check_response.json()["title"] == "Alice Launch Party"


def test_tc034_delete_event_refused_without_a_session(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Alice Launch Party")

    response = client.delete(f"/events/{event['id']}")

    assert response.status_code == 401

    check_response = client.get(f"/events/{event['id']}", headers=_auth_headers(alice_tok))
    assert check_response.status_code == 200


def test_tc035_close_event_refused_without_a_session(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Alice Launch Party")

    response = client.post(f"/events/{event['id']}/close")

    assert response.status_code == 401

    check_response = client.get(f"/events/{event['id']}", headers=_auth_headers(alice_tok))
    assert check_response.status_code == 200


def test_tc036_events_list_only_shows_the_signed_in_organisers_own_events(
    client: TestClient,
) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    alice_event = _create_event(client, alice_tok, "Alice Launch Party")

    bob_tok = _new_organiser(client, "bob@example.com")
    _create_event(client, bob_tok, "Bob Workshop")

    response = client.get("/events", headers=_auth_headers(alice_tok))

    assert response.status_code == 200
    events = response.json()
    assert any(event["id"] == alice_event["id"] for event in events)
    assert not any(event.get("title") == "Bob Workshop" for event in events)


def test_tc037_reading_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")

    response = client.get(f"/events/{bob_event['id']}", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)
    assert "Bob Workshop" not in response.text


def test_tc038_editing_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")

    response = client.put(
        f"/events/{bob_event['id']}",
        json={"title": "Hijacked Title"},
        headers=_auth_headers(alice_tok),
    )

    assert response.status_code in (403, 404)

    check_response = client.get(f"/events/{bob_event['id']}", headers=_auth_headers(bob_tok))
    assert check_response.status_code == 200
    assert check_response.json()["title"] == "Bob Workshop"


def test_tc039_deleting_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")

    response = client.delete(f"/events/{bob_event['id']}", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)

    check_response = client.get(f"/events/{bob_event['id']}", headers=_auth_headers(bob_tok))
    assert check_response.status_code == 200


def test_tc040_closing_another_organisers_event_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")

    response = client.post(f"/events/{bob_event['id']}/close", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)


def test_tc041_reading_another_organisers_guest_list_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")
    _add_rsvp(client, bob_event["id"], "Dana Lee", "dana@example.com", "Yes")

    response = client.get(f"/events/{bob_event['id']}/rsvps", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)
    assert "dana@example.com" not in response.text


def test_tc042_downloading_another_organisers_guest_list_csv_is_refused(
    client: TestClient,
) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")
    _add_rsvp(client, bob_event["id"], "Dana Lee", "dana@example.com", "Yes")

    response = client.get(f"/events/{bob_event['id']}/rsvps.csv", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)
    assert "dana@example.com" not in response.text


def test_tc045_removing_another_organisers_guest_data_is_refused(client: TestClient) -> None:
    alice_tok = _new_organiser(client, "alice@example.com")
    bob_tok = _new_organiser(client, "bob@example.com")
    bob_event = _create_event(client, bob_tok, "Bob Workshop")
    _add_rsvp(client, bob_event["id"], "Dana Lee", "dana@example.com", "Yes", extra_guests=1)

    response = client.delete(f"/events/{bob_event['id']}", headers=_auth_headers(alice_tok))

    assert response.status_code in (403, 404)

    check_response = client.get(f"/events/{bob_event['id']}/rsvps", headers=_auth_headers(bob_tok))
    assert check_response.status_code == 200
    guest_list = check_response.json()
    guests = guest_list["guests"]
    dana = next(rsvp for rsvp in guests if rsvp.get("email") == "dana@example.com")
    assert dana["response"] == "Yes"
    assert dana.get("extraGuests") == 1
