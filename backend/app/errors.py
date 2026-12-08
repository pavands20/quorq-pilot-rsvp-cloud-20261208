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
