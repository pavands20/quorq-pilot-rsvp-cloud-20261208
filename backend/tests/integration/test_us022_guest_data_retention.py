"""US-022: Guest data retention and no consent/erasure workflow (TC-190, TC-192, TC-195, TC-197).

AC-059 proves that after a guest RSVPs and no action is taken, their name and email are
retained and exposed only through the organiser's own guest-list endpoint, never through
the public endpoint, with nothing resembling a consent, export or erasure workflow.
AC-060 proves that deleting an event cascades to remove all of its guest RSVP data and
that the event's public link no longer resolves. AC-061 proves that RSVPs are accepted
without any email ownership or confirmation check, for a new submission and for one that
re-uses an existing email to update the prior answer.
"""

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Autumn Meetup",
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


def test_tc190_guest_name_and_email_are_retained_and_only_visible_to_the_organiser(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Autumn Meetup")
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Liam Carter",
            "email": "liam.carter@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert rsvp_response.status_code == 201, rsvp_response.text
    rsvp_body = str(rsvp_response.json()).lower()
    for forbidden in ("verif", "consent", "erasure", "export"):
        assert forbidden not in rsvp_body, rsvp_response.json()

    guests_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert guests_response.status_code == 200, guests_response.text
    guests = guests_response.json()["guests"]
    matching = [g for g in guests if g["email"] == "liam.carter@example.com"]
    assert len(matching) == 1, guests
    assert matching[0]["name"] == "Liam Carter"

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    allowed_keys = {"title", "start", "timezone", "location", "description", "rsvpOpen"}
    assert set(public_event.keys()) <= allowed_keys, f"unexpected fields: {public_event}"
    public_text = str(public_event).lower()
    for leaked in ("liam", "carter", "@example.com", "headcount", "count"):
        assert leaked not in public_text, f"'{leaked}' leaked in {public_event}"


def test_tc192_deleting_an_event_removes_its_guest_rsvp_data(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Spring Gala")
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Omar Faris",
            "email": "omar.faris@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )
    assert rsvp_response.status_code == 201, rsvp_response.text

    delete_response = auth_client.delete(f"/events/{event['id']}")
    assert delete_response.status_code in (200, 204), delete_response.text

    rsvps_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert rsvps_response.status_code in (403, 404), rsvps_response.text
    assert "omar.faris@example.com" not in str(rsvps_response.json())

    public_response = auth_client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 404, public_response.text
    assert "event not found" in str(public_response.json()).lower()


def test_tc195_rsvp_is_accepted_without_any_email_ownership_or_confirmation_check(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Book Club Meetup")
    link_token = event["linkToken"]

    rsvp_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Test Guest",
            "email": "random.guest@example.com",
            "response": "Yes",
            "extraGuests": 0,
        },
    )
    assert rsvp_response.status_code == 201, rsvp_response.text
    rsvp_body = str(rsvp_response.json()).lower()
    for forbidden in ("pending", "unverified", "verify"):
        assert forbidden not in rsvp_body, rsvp_response.json()

    guests_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert guests_response.status_code == 200, guests_response.text
    guest_list = guests_response.json()
    matching = [g for g in guest_list["guests"] if g["email"] == "random.guest@example.com"]
    assert len(matching) == 1, guest_list
    stored = matching[0]
    assert stored["name"] == "Test Guest"
    assert stored["response"] == "Yes"
    assert guest_list["headcount"] == 1


def test_tc197_resubmitting_with_same_email_updates_the_existing_rsvp(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client, title="Picnic Day")
    link_token = event["linkToken"]

    first_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alex Rowe",
            "email": "alex.rowe@example.com",
            "response": "Yes",
            "extraGuests": 2,
        },
    )
    assert first_response.status_code == 201, first_response.text

    second_response = auth_client.post(
        f"/public/events/{link_token}/rsvp",
        json={
            "name": "Alex Rowe",
            "email": "alex.rowe@example.com",
            "response": "No",
            "extraGuests": 0,
        },
    )
    assert second_response.status_code == 201, second_response.text
    second_rsvp = second_response.json()
    assert second_rsvp["response"] == "No"
    assert second_rsvp["extraGuests"] == 0

    guests_response = auth_client.get(f"/events/{event['id']}/rsvps")
    assert guests_response.status_code == 200, guests_response.text
    guests = guests_response.json()["guests"]
    matching = [g for g in guests if g["email"] == "alex.rowe@example.com"]
    assert len(matching) == 1, guests
    stored = matching[0]
    assert stored["response"] == "No"
    assert stored["extraGuests"] == 0
    assert stored["answeredAt"]
