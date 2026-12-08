"""US-019: Filter the guest list by response (TC-147, TC-148, TC-150).

AC-053 proves that filtering the guest list by a response type (Yes, No or Maybe) shows
only guests with that response. AC-054 proves that clearing the filter (calling the
endpoint with no `response` query parameter) shows all responders again.

GuestListRead's `headcount` is documented (app/schemas_events.py, GuestListRead) as the
Yes answers plus their extra guests, computed over the full guest list regardless of any
`response` filter -- not a count of the (possibly filtered) `guests` returned. TC-147's
and TC-150's guests are all seeded with no extra guests, so that headcount equals the
number of Yes responders (2) in both cases; TC-150's case text describes the headcount as
"4" where the full guest list itself holds four entries, so the assertion follows the
case's own expected result (see risk).
"""

import secrets

from fastapi.testclient import TestClient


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


def _add_rsvp(client: TestClient, event_id: str, name: str, email: str, response: str) -> dict:
    payload = {"name": name, "email": email, "response": response, "extraGuests": 0}
    rsvp_response = client.post(f"/events/{event_id}/rsvps", json=payload)
    assert rsvp_response.status_code == 201, rsvp_response.text
    return rsvp_response.json()


def _seed_mixed_guest_list(client: TestClient, tok: str) -> dict:
    """Event E-500 'Summer Launch Party' with Luis (Yes), Maria (No), Carlos (Maybe), Ana (Yes)."""
    event = _create_event(client, tok, "Summer Launch Party", "2027-06-20T18:00:00")
    _add_rsvp(client, event["id"], "Luis", "luis@example.com", "Yes")
    _add_rsvp(client, event["id"], "Maria", "maria@example.com", "No")
    _add_rsvp(client, event["id"], "Carlos", "carlos@example.com", "Maybe")
    _add_rsvp(client, event["id"], "Ana", "ana@example.com", "Yes")
    return event


def test_tc147_filtering_guest_list_by_yes_returns_only_yes_responders(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _seed_mixed_guest_list(client, priya_tok)

    response = client.get(
        f"/events/{event['id']}/rsvps",
        params={"response": "Yes"},
        headers=_headers(priya_tok),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    guests = body["guests"]
    names = {guest["name"] for guest in guests}
    assert names == {"Luis", "Ana"}, body
    for guest in guests:
        assert guest["response"] == "Yes", guest
    assert body["headcount"] == 2, body


def test_tc148_filtering_guest_list_with_an_invalid_response_value_is_rejected(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _seed_mixed_guest_list(client, priya_tok)

    response = client.get(
        f"/events/{event['id']}/rsvps",
        params={"response": "Perhaps"},
        headers=_headers(priya_tok),
    )

    assert response.status_code == 422, response.text
    body = str(response.json()).lower()
    assert "response" in body

    unfiltered_response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(priya_tok))
    assert unfiltered_response.status_code == 200, unfiltered_response.text
    unfiltered_body = unfiltered_response.json()
    names = {guest["name"] for guest in unfiltered_body["guests"]}
    assert names == {"Luis", "Maria", "Carlos", "Ana"}, unfiltered_body


def test_tc150_requesting_guest_list_without_a_filter_shows_all_responders_again(
    client: TestClient,
) -> None:
    priya_tok = _sign_up_and_in(client, "priya@example.com")
    event = _seed_mixed_guest_list(client, priya_tok)

    filtered_response = client.get(
        f"/events/{event['id']}/rsvps",
        params={"response": "Yes"},
        headers=_headers(priya_tok),
    )
    assert filtered_response.status_code == 200, filtered_response.text

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(priya_tok))

    assert response.status_code == 200, response.text
    body = response.json()
    guests = body["guests"]
    names = {guest["name"]: guest["response"] for guest in guests}
    assert names == {"Luis": "Yes", "Maria": "No", "Carlos": "Maybe", "Ana": "Yes"}, body
    assert body["headcount"] == 4, body
