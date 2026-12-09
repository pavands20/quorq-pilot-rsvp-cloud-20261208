"""US-025: Public event page performance (TC-176, TC-177, TC-179).

AC-066 proves that a guest opening a valid public event page, at demo scale with modest
traffic, gets a response in under 2 seconds -- for a single request, for 20 concurrent
requests, and for the not-found path of an unknown link.
"""

import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

BUDGET_SECONDS = 2.0


def _create_event(signed_in: TestClient, **overrides: object) -> dict:
    payload = {
        "title": "Annual Tech Meetup",
        "location": "Tech Hub, 221B Baker Street",
        "description": "Join us for talks and networking",
        "start": "2027-03-15T18:00:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    payload.update(overrides)
    response = signed_in.post("/events", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_tc176_single_request_to_public_event_page_responds_under_2_seconds(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    started = time.monotonic()
    response = auth_client.get(f"/public/events/{link_token}")
    elapsed = time.monotonic() - started

    assert response.status_code == 200, response.text
    public_event = response.json()
    assert public_event["title"] == "Annual Tech Meetup"
    assert public_event["start"].startswith("2027-03-15T18:00:00")
    assert public_event["timezone"] == "Europe/London"
    assert public_event["location"] == "Tech Hub, 221B Baker Street"
    assert public_event["description"] == "Join us for talks and networking"
    assert elapsed < BUDGET_SECONDS, f"took {elapsed:.3f}s, over the {BUDGET_SECONDS}s budget"


def test_tc177_public_event_page_stays_under_2_seconds_under_modest_concurrent_traffic(
    auth_client: TestClient,
) -> None:
    event = _create_event(auth_client)
    link_token = event["linkToken"]

    def _call() -> tuple[int, dict, float]:
        started = time.monotonic()
        response = auth_client.get(f"/public/events/{link_token}")
        elapsed = time.monotonic() - started
        return response.status_code, response.json(), elapsed

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: _call(), range(20)))

    assert len(results) == 20
    for status_code, body, elapsed in results:
        assert status_code == 200, body
        assert body["title"] == "Annual Tech Meetup"
        assert body["location"] == "Tech Hub, 221B Baker Street"
        assert elapsed < BUDGET_SECONDS, f"took {elapsed:.3f}s, over the {BUDGET_SECONDS}s budget"


def test_tc179_not_found_response_for_an_unknown_link_is_also_returned_quickly(
    client: TestClient,
) -> None:
    started = time.monotonic()
    response = client.get("/public/events/evt-pub-missing-404")
    elapsed = time.monotonic() - started

    assert response.status_code == 404, response.text
    body = response.json()
    assert "not found" in str(body).lower()
    assert elapsed < BUDGET_SECONDS, f"took {elapsed:.3f}s, over the {BUDGET_SECONDS}s budget"
