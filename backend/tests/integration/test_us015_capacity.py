"""US-015: Capacity enforcement (TC-168, TC-170, TC-172, TC-174).

AC-042 proves a new Yes answer is refused once Yes totals plus extra guests reach the
event's capacity, with the guest seeing 'This event is full'. AC-043 proves a No or
Maybe answer is accepted even when the event is at capacity. AC-044 proves Yes answers
are never refused for capacity reasons on an event with no capacity set. AC-045 proves
that when a counted Yes guest changes their answer to No or Maybe, their headcount is
freed and a later Yes can then succeed if space opens.
"""

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Capacity Party",
        "location": "Lakeside Park",
        "description": "Bring a dish to share.",
        "start": "2027-06-20T12:00:00",
        "timezone": "Europe/Berlin",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc168_new_yes_refused_when_event_is_full(auth_client: TestClient) -> None:
    event = _create_event(auth_client, title="E-901", capacity=2)
    link_token = event["linkToken"]

    alice_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert alice_response.status_code == 201, alice_response.text

    bob_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Bob",
            "email": "bob@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert bob_response.status_code in (400, 403, 409, 422), bob_response.text
    message = str(bob_response.json()).lower()
    assert "full" in message

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guest_list = rsvps_response.json()
    guests = guest_list["guests"]
    emails = {r["email"] for r in guests}
    assert "bob@example.com" not in emails

    matching = [r for r in guests if r["email"] == "alice@example.com"]
    assert len(matching) == 1, guests
    assert matching[0]["response"] == "Yes"
    assert matching[0]["extraGuests"] == 1
    assert guest_list["headcount"] == 2


def test_tc170_no_answer_accepted_when_event_is_full(auth_client: TestClient) -> None:
    event = _create_event(auth_client, title="E-901", capacity=2)
    link_token = event["linkToken"]

    alice_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alice",
            "email": "alice@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert alice_response.status_code == 201, alice_response.text

    carol_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Carol",
            "email": "carol@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )
    assert carol_response.status_code == 201, carol_response.text
    carol = carol_response.json()
    assert carol["response"] == "No"
    assert carol["answeredAt"]

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guests = rsvps_response.json()["guests"]
    matching = [r for r in guests if r["email"] == "carol@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "No"
    assert stored["answeredAt"]


def test_tc172_yes_answers_never_refused_when_event_has_no_capacity(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="E-902", capacity=None)
    link_token = event["linkToken"]

    guests = [
        ("Guest One", "guest1@example.com", 4),
        ("Guest Two", "guest2@example.com", 4),
        ("Guest Three", "guest3@example.com", 4),
        ("Guest Four", "guest4@example.com", 4),
        ("Guest Five", "guest5@example.com", 4),
    ]
    for name, email, extra_guests in guests:
        response = auth_client.post(
            f"/public/events/{link_token}/rsvp",
            json={
                "name": name,
                "email": email,
                "response": "Yes",
                "extraGuests": extra_guests,
            },
        )
        assert response.status_code == 201, response.text

    dave_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Dave",
            "email": "dave@example.com",
            "response": "Yes",
            "extraGuests": 3,
        },
    )
    assert dave_response.status_code == 201, dave_response.text
    dave = dave_response.json()
    assert dave["response"] == "Yes"
    assert dave["extraGuests"] == 3

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    guest_list = rsvps_response.json()["guests"]
    matching = [r for r in guest_list if r["email"] == "dave@example.com"]
    assert len(matching) == 1, guest_list
    stored = matching[0]
    assert stored["response"] == "Yes"
    assert stored["extraGuests"] == 3


def test_tc174_changing_yes_to_no_frees_capacity_for_a_later_yes(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="E-903", capacity=2)
    link_token = event["linkToken"]

    erin_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Erin",
            "email": "erin@example.com",
            "response": "Yes",
            "extraGuests": 1,
        },
    )
    assert erin_response.status_code == 201, erin_response.text

    frank_refused_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Frank",
            "email": "frank@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert frank_refused_response.status_code in (400, 403, 409, 422), frank_refused_response.text
    message = str(frank_refused_response.json()).lower()
    assert "full" in message

    erin_update_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Erin",
            "email": "erin@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )
    assert erin_update_response.status_code == 201, erin_update_response.text
    erin_updated = erin_update_response.json()
    assert erin_updated["response"] == "No"

    frank_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Frank",
            "email": "frank@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert frank_response.status_code == 201, frank_response.text
    frank = frank_response.json()
    assert frank["response"] == "Yes"
    assert frank["extraGuests"] == 0

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code == 200, rsvps_response.text
    rsvps_body = rsvps_response.json()
    guests = rsvps_body["guests"]

    erin_matching = [r for r in guests if r["email"] == "erin@example.com"]
    assert len(erin_matching) == 1, guests
    assert erin_matching[0]["response"] == "No"

    frank_matching = [r for r in guests if r["email"] == "frank@example.com"]
    assert len(frank_matching) == 1, guests
    assert frank_matching[0]["response"] == "Yes"
    assert frank_matching[0]["extraGuests"] == 0

    assert rsvps_body["headcount"] == 1, rsvps_body
