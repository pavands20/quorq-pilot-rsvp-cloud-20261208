"""Events and their guest lists: organiser-only management (FR-2..FR-4, FR-7, FR-8).

Every route but the direct guest-intake one requires a valid session
(`current_organiser`, app/routers/__init__.py) and only ever reaches the signed-in
organiser's own events (AC-011): an event that exists but is owned by someone else is
refused exactly like one that does not exist at all, so a caller can never tell the two
apart. No billing, payment or ticket feature exists anywhere here (AC-067).
"""

import csv
import io
import secrets
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.auth import current_user as current_organiser
from app.database import get_db
from app.errors import (
    EVENT_CANNOT_REOPEN_STARTED,
    EVENT_CAPACITY_INVALID,
    EVENT_DESCRIPTION_TOO_LONG,
    EVENT_FULL,
    EVENT_LOCATION_REQUIRED,
    EVENT_LOCATION_TOO_LONG,
    EVENT_NOT_FOUND,
    EVENT_RSVP_CLOSED_STARTED,
    EVENT_START_NOT_FUTURE,
    EVENT_START_REQUIRED,
    EVENT_TIMEZONE_REQUIRED,
    EVENT_TITLE_REQUIRED,
    EVENT_TITLE_TOO_LONG,
    ApiError,
)
from app.models import Event, Rsvp, User
from app.schemas_events import (
    CloseEventRequest,
    DeleteEventResponse,
    EventCreate,
    EventRead,
    EventUpdate,
    MyEventRead,
    RsvpCreate,
    RsvpRead,
)
from app.schemas_rsvp import GuestListRead, PublicRsvpRequest, RsvpResponseValue

router = APIRouter(prefix="/events", tags=["Events"])


def _required_text(value: str | None, error: ApiError) -> str:
    """A required string field (AC-015): refused when missing or blank."""
    if value is None or not value.strip():
        raise HTTPException(error.status_code, error.message)
    return value


def _validated_length(value: str | None, limit: int, error: ApiError) -> None:
    """Refuses a string over its character limit (AC-018)."""
    if value is not None and len(value) > limit:
        raise HTTPException(error.status_code, error.message)


def _zone(timezone: str) -> ZoneInfo:
    """`timezone` as a `ZoneInfo`, or the same refusal a missing timezone gets: an
    unknown name does not name a zone any check (AC-019, AC-020) can proceed with.
    """
    try:
        return ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(
            EVENT_TIMEZONE_REQUIRED.status_code, EVENT_TIMEZONE_REQUIRED.message
        ) from exc


def localize_start(start: datetime, timezone: str) -> datetime:
    """`start` as an aware instant, read as wall-clock time in `timezone` when it
    carries no offset of its own (AC-016). An unknown timezone name is refused the
    same way as a missing one, since neither names a zone creation can proceed with.
    """
    zone = _zone(timezone)
    if start.tzinfo is not None:
        return start.astimezone(zone)
    return start.replace(tzinfo=zone)


def _coerce_start(value: datetime | str | None) -> datetime | None:
    """`value` as a `datetime`, or `None` when it is missing (AC-015).

    `EventCreate.start`/`EventUpdate.start` stay typed as `datetime | str | None`
    (schemas_events.py) so an empty string from a JSON body reaches here instead of
    failing Pydantic's own parsing with a generic 422. A `datetime` built directly, as
    the unit tests do, passes straight through; a string is required, non-blank and a
    valid ISO date-time, or this returns `None` exactly like a value never given at
    all, so the caller raises the one AC-015 "required" message for every such case.
    """
    if value is None:
        return value
    if isinstance(value, datetime):
        return value
    text = value.strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _event_started(event: Event) -> bool:
    """Whether `event`'s start time has already passed (AC-020): `start_at` is the
    absolute instant computed from the wall-clock time the organiser entered and the
    event's own chosen timezone (`localize_start`), so comparing it against the
    current instant evaluates the check against that timezone without redoing the
    conversion.
    """
    return datetime.now(UTC) >= event.start_at


def validate_capacity(value: int | float | str | None) -> int | None:
    """`value` as a whole number from 1 to 1000, or `None` when omitted (AC-017).
    Rejects a fractional number, an out-of-range number, and anything that is not a
    number at all (for example the string "ten"), all with the same message.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise HTTPException(EVENT_CAPACITY_INVALID.status_code, EVENT_CAPACITY_INVALID.message)
    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise HTTPException(EVENT_CAPACITY_INVALID.status_code, EVENT_CAPACITY_INVALID.message)
        number = int(value)
    else:
        text = value.strip()
        try:
            number = int(text)
        except ValueError:
            raise HTTPException(
                EVENT_CAPACITY_INVALID.status_code, EVENT_CAPACITY_INVALID.message
            ) from None
    if not 1 <= number <= 1000:
        raise HTTPException(EVENT_CAPACITY_INVALID.status_code, EVENT_CAPACITY_INVALID.message)
    return number


def validate_event_create(body: EventCreate) -> dict:
    """`body`'s fields, validated and ready to store (AC-014..AC-018): required fields
    present, lengths within their limits, the start time in the future relative to the
    chosen timezone, and capacity a whole number from 1 to 1000. Raises the matching
    `HTTPException` on the first rule a submission breaks.
    """
    title = _required_text(body.title, EVENT_TITLE_REQUIRED)
    location = _required_text(body.location, EVENT_LOCATION_REQUIRED)
    start = _coerce_start(body.start)
    if start is None:
        raise HTTPException(EVENT_START_REQUIRED.status_code, EVENT_START_REQUIRED.message)
    timezone = _required_text(body.timezone, EVENT_TIMEZONE_REQUIRED)

    _validated_length(title, 120, EVENT_TITLE_TOO_LONG)
    _validated_length(location, 200, EVENT_LOCATION_TOO_LONG)
    _validated_length(body.description, 2000, EVENT_DESCRIPTION_TOO_LONG)

    start_at = localize_start(start, timezone)
    if start_at <= datetime.now(UTC):
        raise HTTPException(EVENT_START_NOT_FUTURE.status_code, EVENT_START_NOT_FUTURE.message)

    capacity = validate_capacity(body.capacity)

    return {
        "title": title,
        "description": body.description,
        "location": location,
        "start_at": start_at,
        "timezone": timezone,
        "capacity": capacity,
    }


def generate_link_token() -> str:
    """A fresh public link token (AC-021, AC-022): 32 hex characters from 16 random
    bytes (128 bits), long and random enough that it cannot feasibly be guessed or
    enumerated, and not derived from the event's id or any other field.
    """
    return secrets.token_hex(16)


def _event_read(event: Event) -> EventRead:
    return EventRead(
        id=event.id,
        title=event.title,
        description=event.description,
        location=event.location,
        start=event.start_at,
        timezone=event.timezone,
        capacity=event.capacity,
        rsvps_closed=event.rsvps_closed,
        link_token=event.link_token,
    )


def _rsvp_read(rsvp: Rsvp) -> RsvpRead:
    return RsvpRead(
        id=rsvp.id,
        name=rsvp.name,
        email=rsvp.email,
        response=rsvp.response,
        extra_guests=rsvp.extra_guests,
        answered_at=rsvp.answered_at,
    )


def owned_event(db: DbSession, organiser: User, event_id: str) -> Event:
    """The organiser's own event, or a 404 (AC-011): never reveals that it belongs to
    someone else.
    """
    event = db.get(Event, event_id)
    if event is None or event.organiser_id != organiser.id:
        raise HTTPException(EVENT_NOT_FOUND.status_code, EVENT_NOT_FOUND.message)
    return event


def _normalize_response(value: str) -> str:
    """`value` as one of the canonical "Yes"/"No"/"Maybe" answers (FR-6, AC-050): the
    organiser-facing direct-intake route (`RsvpCreate`) accepts any casing (its field is
    a plain `str`, unlike the public route's case-sensitive `Literal`), so every answer
    is normalised to the same casing before it is stored or compared, keeping the
    headcount and capacity checks (which compare against the literal "Yes") and the
    guest-list filter correct regardless of how the answer was submitted.
    """
    canonical = {"yes": "Yes", "no": "No", "maybe": "Maybe"}
    return canonical.get(value.strip().lower(), value)


def record_rsvp(db: DbSession, event: Event, body: RsvpCreate | PublicRsvpRequest) -> Rsvp:
    """Records `body` as a guest's answer to `event` (FR-5..FR-7): updates the guest's
    earlier answer in place when the same email answers again (FR-6), zeroes extra
    guests for anything but Yes, and refuses a Yes that would push the headcount past
    capacity, or any answer once RSVPs are closed.

    Capacity enforcement (US-015): a new or updated Yes answer is refused with
    `EVENT_FULL` once the event's own Yes total plus everyone's extra guests would
    reach or pass its capacity (AC-042). No/Maybe answers are never refused for
    capacity (AC-043), an event with no capacity set never refuses a Yes for this
    reason either (AC-044), and the guest's own prior Yes answer (when `existing` is
    the same row being updated) is excluded from the headcount it is compared
    against, so a guest who frees their headcount by changing away from Yes lets a
    later Yes succeed once space opens (AC-045).
    """
    if _event_started(event):
        raise HTTPException(
            EVENT_RSVP_CLOSED_STARTED.status_code, EVENT_RSVP_CLOSED_STARTED.message
        )
    if event.rsvps_closed:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "RSVPs are closed for this event.")

    response_value = _normalize_response(body.response)
    existing = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.email == body.email)
    ).first()
    extra_guests = body.extra_guests if response_value == "Yes" else 0

    if response_value == "Yes" and event.capacity is not None:
        others = db.scalars(
            select(Rsvp).where(Rsvp.event_id == event.id, Rsvp.response == "Yes")
        ).all()
        if existing is not None:
            others = [r for r in others if r.id != existing.id]
        headcount = sum(1 + r.extra_guests for r in others) + 1 + extra_guests
        if headcount > event.capacity:
            raise HTTPException(EVENT_FULL.status_code, EVENT_FULL.message)

    now = datetime.now(UTC)
    if existing is not None:
        existing.name = body.name
        existing.response = response_value
        existing.extra_guests = extra_guests
        existing.answered_at = now
        rsvp = existing
    else:
        rsvp = Rsvp(
            id=str(uuid4()),
            event_id=event.id,
            name=body.name,
            email=body.email,
            response=response_value,
            extra_guests=extra_guests,
            answered_at=now,
        )
        db.add(rsvp)
    db.commit()
    return rsvp


@router.get("")
def list_events(
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[MyEventRead]:
    """The signed-in organiser's own events, upcoming first then past, each with
    Yes/No/Maybe counts (AC-030, AC-031), or the empty list when the organiser owns
    none (AC-032).

    Upcoming events (start time not yet reached) are sorted soonest first; past events
    follow, most recently started first, so the whole list reads as "what is coming up,
    then what has already happened".
    """
    events = db.scalars(select(Event).where(Event.organiser_id == organiser.id)).all()
    now = datetime.now(UTC)
    upcoming = sorted((e for e in events if e.start_at > now), key=lambda e: e.start_at)
    past = sorted((e for e in events if e.start_at <= now), key=lambda e: e.start_at, reverse=True)
    ordered = upcoming + past

    counts: dict[str, dict[str, int]] = {}
    if ordered:
        rows = db.scalars(
            select(Rsvp).where(Rsvp.event_id.in_([event.id for event in ordered]))
        ).all()
        for rsvp in rows:
            bucket = counts.setdefault(rsvp.event_id, {"Yes": 0, "No": 0, "Maybe": 0})
            if rsvp.response in bucket:
                bucket[rsvp.response] += 1

    return [
        MyEventRead(
            id=event.id,
            title=event.title,
            start=event.start_at,
            timezone=event.timezone,
            link_token=event.link_token,
            yes_count=counts.get(event.id, {}).get("Yes", 0),
            no_count=counts.get(event.id, {}).get("No", 0),
            maybe_count=counts.get(event.id, {}).get("Maybe", 0),
        )
        for event in ordered
    ]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        EVENT_TITLE_REQUIRED.status_code: {
            "description": (
                f"{EVENT_TITLE_REQUIRED.message} / {EVENT_LOCATION_REQUIRED.message} / "
                f"{EVENT_START_REQUIRED.message} / {EVENT_TIMEZONE_REQUIRED.message} / "
                f"{EVENT_START_NOT_FUTURE.message} / {EVENT_CAPACITY_INVALID.message} / "
                f"{EVENT_TITLE_TOO_LONG.message} / {EVENT_LOCATION_TOO_LONG.message} / "
                f"{EVENT_DESCRIPTION_TOO_LONG.message}"
            ),
        },
    },
)
def create_event(
    body: EventCreate,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    fields = validate_event_create(body)
    event = Event(
        id=str(uuid4()),
        organiser_id=organiser.id,
        rsvps_closed=False,
        link_token=generate_link_token(),
        created_at=datetime.now(UTC),
        **fields,
    )
    db.add(event)
    db.commit()
    return _event_read(event)


@router.get("/{event_id}")
def get_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    return _event_read(owned_event(db, organiser, event_id))


@router.put(
    "/{event_id}",
    responses={
        EVENT_TITLE_REQUIRED.status_code: {
            "description": (
                f"{EVENT_TITLE_REQUIRED.message} / {EVENT_LOCATION_REQUIRED.message} / "
                f"{EVENT_START_REQUIRED.message} / {EVENT_TIMEZONE_REQUIRED.message} / "
                f"{EVENT_START_NOT_FUTURE.message} / {EVENT_CAPACITY_INVALID.message} / "
                f"{EVENT_TITLE_TOO_LONG.message} / {EVENT_LOCATION_TOO_LONG.message} / "
                f"{EVENT_DESCRIPTION_TOO_LONG.message}"
            ),
        },
    },
)
def update_event(
    event_id: str,
    body: EventUpdate,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> EventRead:
    event = owned_event(db, organiser, event_id)
    if body.title is not None:
        _validated_length(body.title, 120, EVENT_TITLE_TOO_LONG)
        event.title = _required_text(body.title, EVENT_TITLE_REQUIRED)
    if body.description is not None:
        _validated_length(body.description, 2000, EVENT_DESCRIPTION_TOO_LONG)
        event.description = body.description
    if body.location is not None:
        _validated_length(body.location, 200, EVENT_LOCATION_TOO_LONG)
        event.location = _required_text(body.location, EVENT_LOCATION_REQUIRED)
    if body.timezone is not None or body.start is not None:
        # The start time is always re-evaluated against the event's chosen timezone
        # (AC-019, AC-020), whether this edit changes the start, the timezone, or
        # both: a new timezone alone must still be checked against the start already
        # stored.
        if body.timezone is not None:
            timezone = _required_text(body.timezone, EVENT_TIMEZONE_REQUIRED)
        else:
            timezone = event.timezone
        if body.start is not None:
            start = _coerce_start(body.start)
            if start is None:
                raise HTTPException(EVENT_START_REQUIRED.status_code, EVENT_START_REQUIRED.message)
            start_at = localize_start(start, timezone)
        else:
            _zone(timezone)
            start_at = event.start_at
        if start_at <= datetime.now(UTC):
            raise HTTPException(EVENT_START_NOT_FUTURE.status_code, EVENT_START_NOT_FUTURE.message)
        event.start_at = start_at
        event.timezone = timezone
    if body.capacity is not None:
        event.capacity = validate_capacity(body.capacity)
    db.commit()
    return _event_read(event)


@router.delete(
    "/{event_id}",
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
    },
)
def delete_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> DeleteEventResponse:
    """Deletes an event the signed-in organiser owns, cascading its RSVPs (AC-027), and
    refuses the request exactly like a 404 for an event owned by someone else (AC-029),
    same as every other `owned_event` route here.
    """
    event = owned_event(db, organiser, event_id)
    db.delete(event)
    db.commit()
    return DeleteEventResponse()


@router.post(
    "/{event_id}/close",
    responses={
        EVENT_CANNOT_REOPEN_STARTED.status_code: {
            "description": EVENT_CANNOT_REOPEN_STARTED.message,
        },
    },
)
def close_event(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
    body: CloseEventRequest | None = None,
) -> EventRead:
    event = owned_event(db, organiser, event_id)
    reopening = body is not None and not body.rsvps_closed
    if reopening and _event_started(event):
        raise HTTPException(
            EVENT_CANNOT_REOPEN_STARTED.status_code, EVENT_CANNOT_REOPEN_STARTED.message
        )
    event.rsvps_closed = body.rsvps_closed if body is not None else True
    db.commit()
    return _event_read(event)


@router.get(
    "/{event_id}/rsvps",
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
    },
)
def list_rsvps(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
    response: RsvpResponseValue | None = None,
) -> GuestListRead:
    """The owning organiser's guest list (AC-050), refused exactly like a 404 for an
    event owned by someone else (AC-051), same as every other `owned_event` route
    here. `response`, when given, narrows `guests` to that answer only; `headcount`
    always counts over every RSVP the event has, filter or not (AC-050).
    """
    event = owned_event(db, organiser, event_id)
    rsvps = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id).order_by(Rsvp.answered_at)
    ).all()
    guests = [r for r in rsvps if response is None or r.response == response]
    headcount = sum(r.extra_guests + 1 for r in rsvps if r.response == "Yes")
    return GuestListRead(
        guests=[_rsvp_read(r) for r in guests],
        headcount=headcount,
    )


@router.get(
    "/{event_id}/rsvps.csv",
    responses={
        EVENT_NOT_FOUND.status_code: {"description": EVENT_NOT_FOUND.message},
    },
)
def download_rsvps_csv(
    event_id: str,
    organiser: Annotated[User, Depends(current_organiser)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    event = owned_event(db, organiser, event_id)
    rsvps = db.scalars(
        select(Rsvp).where(Rsvp.event_id == event.id).order_by(Rsvp.answered_at)
    ).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["name", "email", "response", "extra_guests", "answered_at"])
    for rsvp in rsvps:
        writer.writerow(
            [rsvp.name, rsvp.email, rsvp.response, rsvp.extra_guests, rsvp.answered_at.isoformat()]
        )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{event.id}-rsvps.csv"'},
    )


@router.post(
    "/{event_id}/rsvps",
    status_code=status.HTTP_201_CREATED,
    responses={
        EVENT_RSVP_CLOSED_STARTED.status_code: {
            "description": EVENT_RSVP_CLOSED_STARTED.message,
        },
    },
)
def submit_rsvp_directly(
    event_id: str,
    body: RsvpCreate,
    db: Annotated[DbSession, Depends(get_db)],
) -> RsvpRead:
    """Records an RSVP by the real event id, with no session (FR-5): what a guest's
    public link ultimately does, reachable directly without going through the link.
    """
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(EVENT_NOT_FOUND.status_code, EVENT_NOT_FOUND.message)
    return _rsvp_read(record_rsvp(db, event, body))
