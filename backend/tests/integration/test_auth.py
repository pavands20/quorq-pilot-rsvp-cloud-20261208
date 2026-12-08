"""Sign-in, proved on the test database. Part of the scaffold's test kit.

The `auth_client` fixture (tests/conftest.py) signs in the same way, so a failure here
explains a failure in every test that uses it.
"""

import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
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
