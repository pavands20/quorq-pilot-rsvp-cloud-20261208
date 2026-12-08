"""Pydantic request and response models for events and RSVPs (FR-2..FR-8).

Kept apart from app/schemas.py (generated from the approved API spec and not writable
by the defect fixer) so the events feature can be added without touching it. Every
model is an ApiModel, so its JSON uses camelCase names (app/api_model.py): `start`
stays `start`, but `extra_guests` becomes `extraGuests` and so on.
"""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import model_validator

from app.api_model import ApiModel


def _as_local(start: datetime, timezone: str) -> datetime:
    """`start` shown as wall-clock time in `timezone` (AC-019): what is stored is the
    absolute instant, which the database may hand back in any offset (typically UTC);
    converting it through the event's own chosen timezone recovers the date and start
    time as the organiser entered it, for the organiser and for any guest alike. Left
    unchanged when `timezone` is not one `zoneinfo` recognises, so a response is never
    broken by a value AC-019/AC-020 already refuse at creation or edit time.
    """
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return start
    return start.astimezone(zone)


class EventCreate(ApiModel):
    """POST /events body (AC-014).

    Title, location, start and timezone are required and description and capacity are
    optional, but none of them is constrained here with a Pydantic `Field`: a missing or
    out-of-range value here would fail with a generic 422 before the handler ever saw
    it (US-006.1's own validation step), so every field stays loosely typed and the
    handler checks presence, length, the future-start rule and the capacity range
    itself, returning the exact 400 and message AC-015..AC-018 ask for. `capacity`
    accepts `int | float | str` so a fractional or non-numeric value reaches the
    handler as given, rather than being coerced or rejected by Pydantic first.
    """

    title: str | None = None
    description: str | None = None
    location: str | None = None
    # `datetime | str`, not just `datetime`: a `datetime` built directly (unit tests)
    # passes straight through, but an empty string from a JSON body would otherwise
    # fail Pydantic's own datetime parsing with a generic 422 before the handler ever
    # saw it, instead of the AC-015 "required" message the handler itself returns.
    start: datetime | str | None = None
    timezone: str | None = None
    capacity: int | float | str | None = None


class EventUpdate(ApiModel):
    """PUT /events/{id} body. Every field is optional: only the fields present are
    changed, everything else keeps its prior value.
    """

    title: str | None = None
    description: str | None = None
    location: str | None = None
    start: datetime | str | None = None
    timezone: str | None = None
    capacity: int | None = None


class EventRead(ApiModel):
    """An event as the organiser (or, for `link_token`, a guest) sees it. No billing,
    payment, ticket, recurring, multi-organiser or calendar field exists here (AC-067,
    AC-068). `link_token` is a distinct, high-entropy identifier generated for the
    event's public link (AC-021, AC-022): it is not the event's own id, is not derived
    from it or from any other field, and cannot feasibly be guessed or enumerated.
    """

    id: str
    title: str
    description: str | None = None
    location: str | None = None
    start: datetime
    timezone: str
    capacity: int | None = None
    rsvps_closed: bool = False
    link_token: str | None = None

    @model_validator(mode="after")
    def _localize_start(self) -> "EventRead":
        self.start = _as_local(self.start, self.timezone)
        return self


class MyEventRead(ApiModel):
    """GET /events: one of the signed-in organiser's own events, as the events list
    shows it (AC-030). Lists upcoming events first and past events after them
    (AC-031), and is the empty list when the organiser owns no events (AC-032).
    Carries only what the list needs: date, title and the Yes/No/Maybe counts: no
    description, capacity or link token, which the single-event view already covers.
    """

    id: str
    title: str
    start: datetime
    timezone: str
    link_token: str | None = None
    yes_count: int = 0
    no_count: int = 0
    maybe_count: int = 0

    @model_validator(mode="after")
    def _localize_start(self) -> "MyEventRead":
        self.start = _as_local(self.start, self.timezone)
        return self


class DeleteEventResponse(ApiModel):
    """What DELETE /events/{id} returns once the event and its RSVPs are gone (AC-027)."""

    detail: str = "Event deleted."


class CloseEventRequest(ApiModel):
    """POST /events/{id}/close body. Optional: no body at all means "close"."""

    rsvps_closed: bool = True


class RsvpCreate(ApiModel):
    """POST .../rsvps and POST /public/events/{link_token}/rsvp body."""

    name: str
    email: str
    response: str
    extra_guests: int = 0


class RsvpRead(ApiModel):
    """A guest's answer, as the organiser's guest list shows it."""

    id: str
    name: str
    email: str
    response: str
    extra_guests: int = 0
    answered_at: datetime


class PublicEventRead(ApiModel):
    """GET /public/events/{link_token}: what a guest sees. No names, emails or
    headcount (US-005): just enough to decide whether to answer.
    """

    title: str
    start: datetime
    timezone: str
    location: str | None = None
    description: str | None = None
    rsvp_open: bool = True

    @model_validator(mode="after")
    def _localize_start(self) -> "PublicEventRead":
        self.start = _as_local(self.start, self.timezone)
        return self
