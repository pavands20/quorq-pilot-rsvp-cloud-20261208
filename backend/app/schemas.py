"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from pydantic import EmailStr, Field

from app.api_model import ApiModel


class StubResponse(ApiModel):
    """What a generated route returns until someone implements it.

    A stub that returns a typed body rather than raising keeps the service
    startable and its OpenAPI document complete, so the frontend can be built
    against the agreed shape while the handlers are still being written.
    """

    endpoint: str
    status: str = "not_implemented"
    detail: str = "Scaffolded from the approved API spec; no behaviour yet."


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str


class SignUpRequest(ApiModel):
    """POST /auth/sign-up. Email format and password length are enforced here, at the
    model, so an organiser sees a clear message (AC-002, AC-004) before any handler runs.
    """

    email: EmailStr
    password: str = Field(min_length=8)


class SignUpResponse(ApiModel):
    """What a successful sign-up returns: the new organiser, signed in (AC-001)."""

    id: str
    email: str
    token: str


class SignInRequest(ApiModel):
    """POST /auth/sign-in. Not validated beyond presence: a format or existence check here
    would let a client tell an unregistered email apart from a wrong password (AC-006).
    """

    email: str
    password: str


class SignInResponse(ApiModel):
    """What a successful sign-in returns: the organiser, with a session started (AC-005)."""

    id: str
    email: str
    token: str


class SignOutResponse(ApiModel):
    """What POST /auth/sign-out returns: confirmation that the session is revoked (AC-007)."""

    detail: str = "Signed out."


class MeResponse(ApiModel):
    """What GET /me returns when the session is valid: the signed-in organiser, resolved
    for the SPA on load (AC-010). A session that is expired, signed out or belongs to a
    removed account never reaches this model: it is refused with SESSION_INVALID instead.
    """

    id: str
    email: str
