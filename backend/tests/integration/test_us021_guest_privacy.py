"""US-021: Guest emails kept private (TC-180, TC-182, TC-183, TC-186, TC-187, TC-188).

AC-057 proves that the public event page never shows any guest name, email or headcount,
even when RSVPs exist for the event. AC-058 and NFR-006/NFR-007 prove that only the
event's owning organiser can see guest emails through the guest list and CSV export, that
another organiser is refused both of those and the event itself (view and edit), and that
none of this leaks guest data to the refused caller.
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


def _create_event(
    client: TestClient, tok: str, title: str, start: str, **overrides: object
) -> dict:
    payload = {
        "title": title,
        "location": "Main Hall",
        "description": "A gathering of friends",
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


def test_tc180_public_event_endpoint_omits_guest_name_email_and_headcount(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Summer Picnic", "2027-06-21T12:00:00")

    _add_rsvp(client, event["id"], "Bob", "bob@example.com", "Yes", extra_guests=2)

    response = client.get(f"/public/events/{event['linkToken']}")

    assert response.status_code == 200, response.text
    public_event = response.json()

    allowed_keys = {"title", "start", "timezone", "location", "description", "rsvpOpen"}
    assert set(public_event.keys()) <= allowed_keys, f"unexpected fields: {public_event}"

    assert public_event["title"] == "Summer Picnic"
    assert public_event["location"] == "Main Hall"
    assert public_event["start"].startswith("2027-06-21T12:00:00")
    assert public_event.get("rsvpOpen") is True

    public_text = str(public_event).lower()
    for leaked in ("bob", "@example.com", "headcount", "count"):
        assert leaked not in public_text, f"'{leaked}' leaked in {public_event}"


def test_tc182_owner_can_retrieve_guest_emails_via_guest_list_endpoint(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Team Offsite", "2027-07-05T09:00:00")

    _add_rsvp(client, event["id"], "Dan", "dan@example.com", "Yes", extra_guests=0)

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    body = response.json()
    guests = {guest["email"]: guest for guest in body["guests"]}
    assert "dan@example.com" in guests, body

    dan = guests["dan@example.com"]
    assert dan["name"] == "Dan"
    assert dan["response"] == "Yes"
    assert dan["extraGuests"] == 0
    assert dan["answeredAt"]


def test_tc183_non_owner_organiser_cannot_retrieve_another_organisers_guest_list(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Team Offsite", "2027-07-05T09:00:00")
    _add_rsvp(client, event["id"], "Dan", "dan@example.com", "Yes", extra_guests=0)

    eve_tok = _sign_up_and_in(client, "eve@example.com")

    response = client.get(f"/events/{event['id']}/rsvps", headers=_headers(eve_tok))

    assert response.status_code in (403, 404), response.text
    body = str(response.json())
    assert "dan@example.com" not in body
    assert "guests" not in response.json()


def test_tc186_owners_csv_export_includes_guest_emails(client: TestClient) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Fundraiser Dinner", "2027-08-12T18:00:00")

    _add_rsvp(client, event["id"], "Hana", "hana@example.com", "Yes", extra_guests=0)

    response = client.get(f"/events/{event['id']}/rsvps.csv", headers=_headers(alice_tok))

    assert response.status_code == 200, response.text
    body = response.text
    assert "hana@example.com" in body
    assert "Hana" in body
    assert "Yes" in body


def test_tc187_non_owner_cannot_export_another_organisers_guest_list_csv(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Fundraiser Dinner", "2027-08-12T18:00:00")
    _add_rsvp(client, event["id"], "Hana", "hana@example.com", "Yes", extra_guests=0)

    ivan_tok = _sign_up_and_in(client, "ivan@example.com")

    response = client.get(f"/events/{event['id']}/rsvps.csv", headers=_headers(ivan_tok))

    assert response.status_code in (403, 404), response.text
    assert "hana@example.com" not in response.text
    assert "Hana" not in response.text


def test_tc188_non_owner_organiser_cannot_view_or_edit_another_organisers_event(
    client: TestClient,
) -> None:
    alice_tok = _sign_up_and_in(client, "alice@example.com")
    event = _create_event(client, alice_tok, "Garden Party", "2027-09-15T16:00:00")

    grace_tok = _sign_up_and_in(client, "grace@example.com")

    get_response = client.get(f"/events/{event['id']}", headers=_headers(grace_tok))
    assert get_response.status_code in (403, 404), get_response.text
    assert "Garden Party" not in str(get_response.json())

    put_response = client.put(
        f"/events/{event['id']}", json={"title": "Hacked Title"}, headers=_headers(grace_tok)
    )
    assert put_response.status_code in (403, 404), put_response.text

    owner_get_response = client.get(f"/events/{event['id']}", headers=_headers(alice_tok))
    assert owner_get_response.status_code == 200, owner_get_response.text
    assert owner_get_response.json()["title"] == "Garden Party"
