"""Pydantic request model for the public RSVP endpoint (US-013, AC-036..AC-039).

Kept apart from app/schemas_events.py's looser `RsvpCreate` (still used by the
organiser-facing direct-intake route in app/routers/events.py), because a guest
answering through the public link is held to the full set of format and range
rules AC-036..AC-039 ask for, declared here rather than left to the handler.
The response reuses `RsvpRead` (app/schemas_events.py): it already carries every
field a confirmation needs (response, extra guests, answered_at).
"""

from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.api_model import ApiModel
from app.schemas_events import RsvpRead

RsvpResponseValue = Literal["Yes", "No", "Maybe"]


class PublicRsvpRequest(ApiModel):
    """POST /public/events/{link_token}/rsvp body.

    `name` must be present and not blank, and `email` a valid format (AC-037):
    Pydantic's own presence and `EmailStr` checks return the field-level 422 a guest
    needs before the handler ever runs. `extra_guests` only matters for a Yes answer
    (AC-038, AC-039): a No or Maybe submission has it zeroed here regardless of what
    was sent, since extra guests apply only to Yes and never need to be refused for a
    response that is about to ignore them; a Yes submission outside 0-5 is refused
    with a clear range message.
    """

    name: str = Field(min_length=1)
    email: EmailStr
    response: RsvpResponseValue
    extra_guests: int = 0

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name is required.")
        return value

    @model_validator(mode="after")
    def _extra_guests_rule(self) -> "PublicRsvpRequest":
        if self.response != "Yes":
            # AC-038: ignored and treated as zero for No/Maybe, never refused.
            self.extra_guests = 0
        elif not 0 <= self.extra_guests <= 5:
            # AC-039: only a Yes answer is held to the 0-5 range.
            raise ValueError("Extra guests must be between 0 and 5.")
        return self


class GuestListRead(ApiModel):
    """GET /events/{id}/rsvps: the owning organiser's guest list (AC-050).

    `guests` carries each guest's name, email, response, extra guests and answer
    time (`RsvpRead`, app/schemas_events.py). `headcount` is the Yes answers plus
    their extra guests, computed over the full guest list regardless of any
    `response` filter applied to `guests`, so it always answers "how many are
    coming" (AC-050). Empty `guests` and a `headcount` of 0 are valid (AC-052):
    an event with no RSVPs yet, not an error.
    """

    guests: list[RsvpRead] = []
    headcount: int = 0
