"""US-005: No password recovery (assumption).

Proves that a forgotten password cannot be recovered: sign-in failures stay generic with
no reset/recovery flow offered, and the only way back into an account is its original
password (not a wrong password, not a new sign-up with the same email).
"""

import secrets

from fastapi.testclient import TestClient


def test_tc016_sign_in_with_wrong_password_returns_only_a_generic_error_no_recovery_option(
    client: TestClient,
) -> None:
    email = "dana@example.com"
    pw = secrets.token_urlsafe(16)[:9]
    wrong_pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    signin_response = client.post("/auth/sign-in", json={"email": email, "password": wrong_pw})

    assert signin_response.status_code == 401
    assert not signin_response.json().get("token")

    message = str(signin_response.json()).lower()
    for term in ("reset", "recover", "recovery", "forgot"):
        assert term not in message

    me_response = client.get("/me")
    assert me_response.status_code == 401


def test_tc018_only_the_original_password_grants_access_after_a_failed_attempt(
    client: TestClient,
) -> None:
    email = "omar@example.com"
    pw = secrets.token_urlsafe(16)[:9]
    wrong_pw = secrets.token_urlsafe(16)[:9]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    wrong_response = client.post("/auth/sign-in", json={"email": email, "password": wrong_pw})
    assert wrong_response.status_code == 401
    assert not wrong_response.json().get("token")

    correct_response = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert correct_response.status_code == 200
    tok = correct_response.json()["token"]
    assert tok

    me_response = client.get("/me", headers={"Authorization": f"Bearer {tok}"})
    assert me_response.status_code == 200
    assert me_response.json()["email"] == email


def test_tc019_creating_a_new_account_with_the_same_email_does_not_bypass_the_need_for_the_original_password(
    client: TestClient,
) -> None:
    email = "priya@example.com"
    pw = secrets.token_urlsafe(16)[:9]
    new_pw = secrets.token_urlsafe(16)[:12]

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201)

    retry_response = client.post("/auth/sign-up", json={"email": email, "password": new_pw})

    assert retry_response.status_code in (400, 409)
    assert not retry_response.json().get("token")
    message = str(retry_response.json()).lower()
    assert "already" in message
    assert "registered" in message

    original_signin = client.post("/auth/sign-in", json={"email": email, "password": pw})
    assert original_signin.status_code == 200
    assert original_signin.json().get("token")

    new_signin = client.post("/auth/sign-in", json={"email": email, "password": new_pw})
    assert new_signin.status_code == 401
