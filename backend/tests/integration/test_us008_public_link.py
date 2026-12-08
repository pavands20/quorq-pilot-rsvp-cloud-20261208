"""US-008: Unique hard-to-guess public link per event (TC-081, TC-083, TC-084).

AC-021 proves that an organiser can see and copy their event's unique public link when
viewing it in their management pages (GET /events/{id}). AC-022 proves that distinct
events get distinct, long, random-looking link tokens that cannot feasibly be guessed or
enumerated, and that tampering with or enumerating a token never resolves to a real
event.
"""

import secrets

from fastapi.testclient import TestClient


def test_tc081_created_event_has_a_retrievable_public_link(client: TestClient) -> None:
    email = "organiser1@example.com"
    pw = secrets.token_urlsafe(16)

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201), signup_response.text
    tok = signup_response.json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    payload = {
        "title": "Spring Meetup",
        "location": "Community Hall, London",
        "description": "A casual spring meetup for neighbours",
        "start": "2027-03-20T10:00:00",
        "timezone": "Europe/London",
        "capacity": 50,
    }
    create_response = client.post("/events", json=payload, headers=headers)
    assert create_response.status_code == 201, create_response.text
    event = create_response.json()
    link_token = event.get("linkToken")
    assert link_token, f"no public link token in {event}"

    get_response = client.get(f"/events/{event['id']}", headers=headers)
    assert get_response.status_code == 200, get_response.text
    fetched_event = get_response.json()
    assert fetched_event["id"] == event["id"]
    assert fetched_event.get("linkToken") == link_token

    public_response = client.get(f"/public/events/{link_token}")
    assert public_response.status_code == 200, public_response.text
    public_event = public_response.json()
    assert public_event["title"] == "Spring Meetup"
    assert public_event["location"] == "Community Hall, London"
    assert public_event["description"] == "A casual spring meetup for neighbours"
    assert public_event["start"].startswith("2027-03-20T10:00:00")
    assert "rsvpsClosed" in public_event or "rsvpOpen" in public_event

    public_text = str(public_event).lower()
    assert "name" not in public_text
    assert "email" not in public_text
    assert "headcount" not in public_text
    assert "guest" not in public_text or "guestlimit" not in public_text


def test_tc083_two_events_get_distinct_long_random_link_tokens(client: TestClient) -> None:
    email = "organiser3@example.com"
    pw = secrets.token_urlsafe(16)

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201), signup_response.text
    tok = signup_response.json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    book_club_payload = {
        "title": "Book Club",
        "location": "Library Room 2",
        "description": "Monthly book club",
        "start": "2027-04-01T18:00:00",
        "timezone": "Europe/London",
        "capacity": 20,
    }
    book_club_response = client.post("/events", json=book_club_payload, headers=headers)
    assert book_club_response.status_code == 201, book_club_response.text
    book_club = book_club_response.json()
    book_club_token = book_club.get("linkToken")
    assert book_club_token
    assert len(book_club_token) >= 20
    assert book_club_token.isalnum()

    quiz_night_payload = {
        "title": "Quiz Night",
        "location": "The Pub",
        "description": "Weekly quiz night",
        "start": "2027-04-02T19:00:00",
        "timezone": "Europe/London",
        "capacity": 30,
    }
    quiz_night_response = client.post("/events", json=quiz_night_payload, headers=headers)
    assert quiz_night_response.status_code == 201, quiz_night_response.text
    quiz_night = quiz_night_response.json()
    quiz_night_token = quiz_night.get("linkToken")
    assert quiz_night_token
    assert len(quiz_night_token) >= 20
    assert quiz_night_token.isalnum()

    list_response = client.get("/events", headers=headers)
    assert list_response.status_code == 200, list_response.text
    events = list_response.json()
    titles = {e["title"]: e for e in events}
    assert "Book Club" in titles
    assert "Quiz Night" in titles

    listed_book_club_token = titles["Book Club"].get("linkToken")
    listed_quiz_night_token = titles["Quiz Night"].get("linkToken")
    assert listed_book_club_token == book_club_token
    assert listed_quiz_night_token == quiz_night_token

    assert listed_book_club_token != listed_quiz_night_token

    # Not a short sequence or simple increment of each other.
    assert listed_quiz_night_token != listed_book_club_token[:-1] + chr(
        ord(listed_book_club_token[-1]) + 1
    )
    common_prefix_length = 0
    for left, right in zip(listed_book_club_token, listed_quiz_night_token, strict=False):
        if left != right:
            break
        common_prefix_length += 1
    assert common_prefix_length < 8, "tokens share a long guessable prefix"

    # Neither derivable from the event's id or title.
    assert listed_book_club_token != titles["Book Club"]["id"]
    assert listed_quiz_night_token != titles["Quiz Night"]["id"]
    assert "bookclub" not in listed_book_club_token.lower().replace(" ", "")
    assert "quiznight" not in listed_quiz_night_token.lower().replace(" ", "")


def test_tc084_guessed_or_tampered_link_token_is_refused(client: TestClient) -> None:
    email = "organiser3@example.com"
    pw = secrets.token_urlsafe(16)

    signup_response = client.post("/auth/sign-up", json={"email": email, "password": pw})
    assert signup_response.status_code in (200, 201), signup_response.text
    tok = signup_response.json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}

    book_club_payload = {
        "title": "Book Club",
        "location": "Library Room 2",
        "description": "Monthly book club",
        "start": "2027-04-01T18:00:00",
        "timezone": "Europe/London",
        "capacity": 20,
    }
    create_response = client.post("/events", json=book_club_payload, headers=headers)
    assert create_response.status_code == 201, create_response.text
    book_club = create_response.json()
    real_token = book_club["linkToken"]

    tampered_token = real_token[:-2] + "00"
    tampered_response = client.get(f"/public/events/{tampered_token}")
    assert tampered_response.status_code == 404, tampered_response.text

    short_guess_response = client.get("/public/events/1")
    assert short_guess_response.status_code == 404, short_guess_response.text

    letters_guess_response = client.get("/public/events/abc")
    assert letters_guess_response.status_code == 404, letters_guess_response.text

    # The real link still resolves to the event.
    still_resolves = client.get(f"/public/events/{real_token}")
    assert still_resolves.status_code == 200, still_resolves.text
    assert still_resolves.json()["title"] == "Book Club"
