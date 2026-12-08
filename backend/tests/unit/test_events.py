"""Unit tests for the POST /events validation logic (US-006.1, AC-014..AC-018)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException

from app.errors import (
    EVENT_CAPACITY_INVALID,
    EVENT_DESCRIPTION_TOO_LONG,
    EVENT_LOCATION_REQUIRED,
    EVENT_LOCATION_TOO_LONG,
    EVENT_START_NOT_FUTURE,
    EVENT_START_REQUIRED,
    EVENT_TIMEZONE_REQUIRED,
    EVENT_TITLE_REQUIRED,
    EVENT_TITLE_TOO_LONG,
)
from app.routers.events import localize_start, validate_capacity, validate_event_create
from app.schemas_events import EventCreate

_FUTURE = datetime.now(UTC) + timedelta(days=30)
_PAST = datetime.now(UTC) - timedelta(days=1)


def _valid_body(**overrides: object) -> EventCreate:
    data: dict[str, object] = {
        "title": "Workshop",
        "location": "Hall",
        "start": _FUTURE.replace(tzinfo=None),
        "timezone": "Europe/London",
        "description": None,
        "capacity": None,
    }
    data.update(overrides)
    return EventCreate(**data)


def test_ac014_a_fully_valid_submission_is_accepted() -> None:
    fields = validate_event_create(_valid_body(description="A nice event.", capacity=150))
    assert fields["title"] == "Workshop"
    assert fields["location"] == "Hall"
    assert fields["capacity"] == 150
    assert fields["description"] == "A nice event."


def test_ac014_optional_fields_can_be_omitted() -> None:
    fields = validate_event_create(_valid_body())
    assert fields["description"] is None
    assert fields["capacity"] is None


def test_ac015_rejects_a_missing_title() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(title=None))
    assert exc.value.status_code == EVENT_TITLE_REQUIRED.status_code
    assert exc.value.detail == EVENT_TITLE_REQUIRED.message


def test_ac015_rejects_a_blank_title() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(title="   "))
    assert exc.value.detail == EVENT_TITLE_REQUIRED.message


def test_ac015_rejects_a_missing_location() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(location=None))
    assert exc.value.status_code == EVENT_LOCATION_REQUIRED.status_code
    assert exc.value.detail == EVENT_LOCATION_REQUIRED.message


def test_ac015_rejects_a_missing_start() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(start=None))
    assert exc.value.status_code == EVENT_START_REQUIRED.status_code
    assert exc.value.detail == EVENT_START_REQUIRED.message


def test_ac015_rejects_a_missing_timezone() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(timezone=None))
    assert exc.value.status_code == EVENT_TIMEZONE_REQUIRED.status_code
    assert exc.value.detail == EVENT_TIMEZONE_REQUIRED.message


def test_ac016_rejects_a_start_time_not_in_the_future() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(start=_PAST.replace(tzinfo=None)))
    assert exc.value.status_code == EVENT_START_NOT_FUTURE.status_code
    assert exc.value.detail == EVENT_START_NOT_FUTURE.message


def test_ac016_localizes_a_naive_start_in_the_chosen_timezone() -> None:
    # Noon in Los Angeles is still morning in UTC: localizing must shift the instant,
    # not just tag it with the zone's name.
    naive_noon = datetime(2030, 6, 1, 12, 0, 0)
    aware = localize_start(naive_noon, "America/Los_Angeles")
    assert aware.utcoffset() is not None
    assert aware.astimezone(UTC).hour in (19, 20)


def test_ac016_an_unknown_timezone_is_refused() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(timezone="Not/AZone"))
    assert exc.value.status_code == EVENT_TIMEZONE_REQUIRED.status_code


@pytest.mark.parametrize("capacity", [0, 1001, 2.5, "ten", -5])
def test_ac017_rejects_invalid_capacity_values(capacity: object) -> None:
    with pytest.raises(HTTPException) as exc:
        validate_capacity(capacity)
    assert exc.value.status_code == EVENT_CAPACITY_INVALID.status_code
    assert exc.value.detail == EVENT_CAPACITY_INVALID.message


@pytest.mark.parametrize("capacity", [1, 1000, "500", 250.0])
def test_ac017_accepts_capacity_at_and_within_the_boundaries(capacity: object) -> None:
    result = validate_capacity(capacity)
    assert result == int(float(capacity))


def test_ac017_omitted_capacity_stays_none() -> None:
    assert validate_capacity(None) is None


def test_ac018_rejects_a_title_over_120_characters() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(title="A" * 121))
    assert exc.value.status_code == EVENT_TITLE_TOO_LONG.status_code
    assert exc.value.detail == EVENT_TITLE_TOO_LONG.message


def test_ac018_accepts_a_title_at_exactly_120_characters() -> None:
    fields = validate_event_create(_valid_body(title="A" * 120))
    assert fields["title"] == "A" * 120


def test_ac018_rejects_a_location_over_200_characters() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(location="B" * 201))
    assert exc.value.status_code == EVENT_LOCATION_TOO_LONG.status_code
    assert exc.value.detail == EVENT_LOCATION_TOO_LONG.message


def test_ac018_accepts_a_location_at_exactly_200_characters() -> None:
    fields = validate_event_create(_valid_body(location="B" * 200))
    assert fields["location"] == "B" * 200


def test_ac018_rejects_a_description_over_2000_characters() -> None:
    with pytest.raises(HTTPException) as exc:
        validate_event_create(_valid_body(description="C" * 2001))
    assert exc.value.status_code == EVENT_DESCRIPTION_TOO_LONG.status_code
    assert exc.value.detail == EVENT_DESCRIPTION_TOO_LONG.message


def test_ac018_accepts_a_description_at_exactly_2000_characters() -> None:
    fields = validate_event_create(_valid_body(description="C" * 2000))
    assert fields["description"] == "C" * 2000
