"""GET /me: resolve the current session for the SPA on load (US-004).

A stub: the response shape and the error it can return are declared here so the
frontend's generated client and the integration tests can be built against them.
Checking the session (expired through inactivity, ended by sign-out, or belonging to a
removed account, all refused the same way per AC-010) is implemented in a later step.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import SESSION_INVALID
from app.schemas import MeResponse

router = APIRouter(tags=["Auth"])

_bearer = HTTPBearer(auto_error=False)


@router.get(
    "/me",
    response_model=MeResponse,
    responses={
        SESSION_INVALID.status_code: {
            "description": SESSION_INVALID.message,
        },
    },
)
def me(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> MeResponse:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet.")
