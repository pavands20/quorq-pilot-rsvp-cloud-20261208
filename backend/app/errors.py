"""Error codes the API's endpoints declare and raise.

One named constant per error an endpoint can return, pairing the HTTP status with the
message the client sees, so a route's `responses=` and the `HTTPException` (or the
validation error Pydantic raises) it eventually produces never drift apart.
"""

from dataclasses import dataclass

from fastapi import status


@dataclass(frozen=True)
class ApiError:
    status_code: int
    message: str


# POST /auth/sign-up (AC-003): the email on the request already has an account.
EMAIL_ALREADY_REGISTERED = ApiError(status.HTTP_409_CONFLICT, "This email is already registered.")

# POST /auth/sign-up (AC-004): raised by Pydantic's EmailStr validation on SignUpRequest.
INVALID_EMAIL = ApiError(status.HTTP_422_UNPROCESSABLE_ENTITY, "A valid email is required.")

# POST /auth/sign-up (AC-002): raised by the min_length constraint on SignUpRequest.password.
PASSWORD_TOO_SHORT = ApiError(
    status.HTTP_422_UNPROCESSABLE_ENTITY, "Password must be at least 8 characters."
)

# POST /auth/sign-in (AC-006): email and password do not match a registered account.
# One generic message for both a wrong password and an unregistered email, so the
# response never reveals whether the email exists.
INVALID_CREDENTIALS = ApiError(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")

# POST /auth/sign-out, and any organiser page (AC-008, AC-009): the session token is
# missing, already revoked, expired through inactivity, or belongs to a removed account.
# One message for all of these, so a client never learns which case it hit.
SESSION_INVALID = ApiError(
    status.HTTP_401_UNAUTHORIZED, "Session is invalid or expired. Sign in again."
)

# POST /events (AC-015): one of the four required fields was left empty.
EVENT_TITLE_REQUIRED = ApiError(status.HTTP_400_BAD_REQUEST, "Title is required.")
EVENT_LOCATION_REQUIRED = ApiError(status.HTTP_400_BAD_REQUEST, "Location is required.")
EVENT_START_REQUIRED = ApiError(status.HTTP_400_BAD_REQUEST, "Date and start time are required.")
EVENT_TIMEZONE_REQUIRED = ApiError(status.HTTP_400_BAD_REQUEST, "Timezone is required.")

# POST /events (AC-016): the start time is not in the future relative to the chosen timezone.
EVENT_START_NOT_FUTURE = ApiError(status.HTTP_400_BAD_REQUEST, "Start time must be in the future.")

# POST /events (AC-017): capacity is not a whole number from 1 to 1000.
EVENT_CAPACITY_INVALID = ApiError(
    status.HTTP_400_BAD_REQUEST, "Capacity must be a whole number from 1 to 1000."
)

# POST /events (AC-018): title, location or description is over its character limit.
EVENT_TITLE_TOO_LONG = ApiError(
    status.HTTP_400_BAD_REQUEST, "Title must be at most 120 characters."
)
EVENT_LOCATION_TOO_LONG = ApiError(
    status.HTTP_400_BAD_REQUEST, "Location must be at most 200 characters."
)
EVENT_DESCRIPTION_TOO_LONG = ApiError(
    status.HTTP_400_BAD_REQUEST, "Description must be at most 2000 characters."
)

# POST /events/{id}/close (AC-020): RSVPs cannot be reopened once the event's start
# time, evaluated in its own chosen timezone, has already passed.
EVENT_CANNOT_REOPEN_STARTED = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "RSVPs cannot be reopened because the start time has already passed.",
)

# POST .../rsvps and POST /public/events/{link_token}/rsvp (AC-020): the event's start
# time, evaluated in its own chosen timezone, has already passed, so RSVPs auto-close
# even when the organiser never closed them explicitly.
EVENT_RSVP_CLOSED_STARTED = ApiError(
    status.HTTP_403_FORBIDDEN, "RSVPs are closed because the event has started."
)

# GET/PUT/DELETE /events/{id} and its sub-routes (AC-011, AC-029): the event does not
# exist, or exists but is owned by another organiser. One message and status for both,
# so a caller can never tell an event that is not theirs from one that was never there.
EVENT_NOT_FOUND = ApiError(status.HTTP_404_NOT_FOUND, "Event not found.")

# POST /public/events/{link_token}/rsvp (AC-037): raised by Pydantic's presence and
# min_length checks on PublicRsvpRequest.name.
RSVP_NAME_REQUIRED = ApiError(status.HTTP_422_UNPROCESSABLE_ENTITY, "Name is required.")

# POST /public/events/{link_token}/rsvp (AC-037): raised by Pydantic's EmailStr
# validation on PublicRsvpRequest.email.
RSVP_INVALID_EMAIL = ApiError(status.HTTP_422_UNPROCESSABLE_ENTITY, "A valid email is required.")

# POST /public/events/{link_token}/rsvp (AC-039): a Yes response with extra guests
# outside 0-5. A No or Maybe response is never refused for this (AC-038): it has its
# extra guests zeroed instead, on PublicRsvpRequest itself.
RSVP_EXTRA_GUESTS_RANGE = ApiError(
    status.HTTP_422_UNPROCESSABLE_ENTITY, "Extra guests must be between 0 and 5."
)

# POST /public/events/{link_token}/rsvp (AC-042): a new Yes answer is refused because
# the event has a capacity and existing Yes answers plus their extra guests already
# reached it. Never raised for No/Maybe (AC-043) or for an event with no capacity set
# (AC-044); a guest who frees their headcount by changing away from Yes can open space
# for a later Yes again (AC-045).
EVENT_FULL = ApiError(status.HTTP_409_CONFLICT, "This event is full.")
