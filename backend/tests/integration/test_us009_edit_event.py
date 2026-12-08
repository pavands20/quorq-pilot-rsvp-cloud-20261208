"""US-009: Edit my own event (TC-066, TC-068, TC-071).

AC-023 proves that a full valid edit to an owned event is stored and shown consistently
on the owner's event, the owner's list and the public page. AC-024 proves that each field
rule violation on PUT /events/{id} (empty required field, start time not in the future,
capacity out of 1-1000, description over its length limit) is rejected with a clear
message and the event keeps its previous valid values. AC-025 and NFR-006 prove that an
organiser is refused both viewing and editing another organiser's event, and that the
other organiser's event is left unchanged.
"""

import secrets

from fastapi.testclient import TestClient


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Autumn Meetup",
        "location": "Community Hall, Pune",
        "description": "Networking event for local professionals",
        "start": "2027-03-20T10:00:00",
        "timezone": "Asia/Kolkata",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc066_edit_all_fields_of_an_owned_event_and_see_changes_everywhere(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)

    update_payload = {
        "title": "Autumn Meetup Rescheduled",
        "location": "Grand Hall, Pune",
        "description": "Updated networking event details",
        "start": "2027-03-25T15:00:00",
        "timezone": "Asia/Kolkata",
        "capacity": 80,
    }
    update_response = auth_client.put(f"/events/{event['id']}", json=update_payload)

    assert update_response.status_code == 200, update_response.text
    updated = update_response.json()
    assert updated["title"] == "Autumn Meetup Rescheduled"
    assert updated["location"] == "Grand Hall, Pune"
    assert updated["description"] == "Updated networking event details"
    assert updated["start"].startswith("2027-03-25T15:00:00")
    assert updated["capacity"] == 80

    get_response = auth_client.get(f"/events/{event['id']}")
    assert get_response.status_code == 200, get_response.text
    fetched = get_response.json()
    assert fetched["title"] == "Autumn Meetup Rescheduled"
    assert fetched["location"] == "Grand Hall, Pune"
    assert fetched["description"] == "Updated networking event details"
    assert fetched["start"].startswith("2027-03-25T15:00:00")
    assert fetched["capacity"] == 80

    list_response = auth_client.get("/events")
    assert list_response.status_code == 200, list_response.text
    listed = next((e for e in list_response.json() if e["id"] == event["id"]), None)
    assert listed is not None, "the edited event is missing from the owner's list"
    assert listed["title"] == "Autumn Meetup Rescheduled"
    for count_field in ("yesCount", "noCount", "maybeCount"):
        if count_field in listed:
            assert listed[count_field] == 0

    public_response = auth_client.get(f"/public/events/{event['linkToken']}")
    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    assert public_event["title"] == "Autumn Meetup Rescheduled"
    assert public_event["location"] == "Grand Hall, Pune"
    assert public_event["description"] == "Updated networking event details"
    assert public_event["start"].startswith("2027-03-25T15:00:00")


def test_tc068_invalid_field_values_are_rejected_and_the_prior_values_are_kept(
    auth_client: TestClient,
) -> None:
    event = _create_event(
        auth_client,
        title="Spring Fest",
        start="2027-04-01T10:00:00",
        capacity=100,
        description="Community gathering with food, music and games.",
    )

    def _full_body(**overrides: object) -> dict:
        body = {
            "title": "Spring Fest",
            "start": "2027-04-01T10:00:00",
            "timezone": "Asia/Kolkata",
            "location": "Community Hall, Pune",
            "capacity": 100,
            "description": "Community gathering with food, music and games.",
        }
        body.update(overrides)
        return body

    empty_title_response = auth_client.put(f"/events/{event['id']}", json=_full_body(title=""))
    assert empty_title_response.status_code == 400, empty_title_response.text
    message = str(empty_title_response.json()).lower()
    assert "title" in message
    assert "required" in message

    past_start_response = auth_client.put(
        f"/events/{event['id']}", json=_full_body(start="2020-01-01T09:00:00")
    )
    assert past_start_response.status_code == 400, past_start_response.text
    message = str(past_start_response.json()).lower()
    assert "future" in message

    zero_capacity_response = auth_client.put(f"/events/{event['id']}", json=_full_body(capacity=0))
    assert zero_capacity_response.status_code == 400, zero_capacity_response.text
    message = str(zero_capacity_response.json()).lower()
    assert "capacity" in message
    assert "1" in message and "1000" in message

    over_capacity_response = auth_client.put(
        f"/events/{event['id']}", json=_full_body(capacity=1001)
    )
    assert over_capacity_response.status_code == 400, over_capacity_response.text
    message = str(over_capacity_response.json()).lower()
    assert "capacity" in message
    assert "1" in message and "1000" in message

    long_description_response = auth_client.put(
        f"/events/{event['id']}", json=_full_body(description="D" * 5001)
    )
    assert long_description_response.status_code == 400, long_description_response.text
    message = str(long_description_response.json()).lower()
    assert "description" in message

    get_response = auth_client.get(f"/events/{event['id']}")
    assert get_response.status_code == 200, get_response.text
    fetched = get_response.json()
    assert fetched["title"] == "Spring Fest"
    assert fetched["start"].startswith("2027-04-01T10:00:00")
    assert fetched["capacity"] == 100
    assert fetched["description"] == "Community gathering with food, music and games."


def test_tc071_organiser_cannot_view_or_edit_another_organisers_event(
    client: TestClient, auth_client: TestClient
) -> None:
    diego_email = f"diego-{secrets.token_urlsafe(8)}@example.com"
    diego_pw = secrets.token_urlsafe(16)
    signup_response = client.post(
        "/auth/sign-up", json={"email": diego_email, "password": diego_pw}
    )
    assert signup_response.status_code in (200, 201), signup_response.text
    diego_tok = signup_response.json()["token"]
    diego_headers = {"Authorization": f"Bearer {diego_tok}"}

    diego_event_response = client.post(
        "/events",
        json={
            "title": "Diego's Workshop",
            "location": "Diego's Hall",
            "description": "A workshop run by Diego",
            "start": "2027-05-10T10:00:00",
            "timezone": "Europe/London",
            "capacity": 30,
        },
        headers=diego_headers,
    )
    assert diego_event_response.status_code == 201, diego_event_response.text
    diego_event = diego_event_response.json()

    priya_get_response = auth_client.get(f"/events/{diego_event['id']}")
    assert priya_get_response.status_code in (403, 404), priya_get_response.text

    priya_put_response = auth_client.put(
        f"/events/{diego_event['id']}", json={"title": "Hacked Title"}
    )
    assert priya_put_response.status_code in (403, 404), priya_put_response.text

    diego_get_response = client.get(f"/events/{diego_event['id']}", headers=diego_headers)
    assert diego_get_response.status_code == 200, diego_get_response.text
    assert diego_get_response.json()["title"] == "Diego's Workshop"
