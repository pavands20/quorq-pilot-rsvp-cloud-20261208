"""POST /auth/sign-in: verify an organiser's credentials and start a session (US-002).

A stub: the request/response shape and the error it can return are declared here so the
frontend's generated client and the integration tests can be built against them. Verifying
the password, starting the server-side session and the generic-error behaviour that never
reveals whether the email exists (AC-006) are implemented in a later step, not here.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import INVALID_CREDENTIALS, SESSION_INVALID
from app.schemas import SignInRequest, SignInResponse, SignOutResponse

router = APIRouter(prefix="/auth", tags=["Auth"])

_bearer = HTTPBearer(auto_error=False)


@router.post(
    "/sign-in",
    response_model=SignInResponse,
    responses={
        INVALID_CREDENTIALS.status_code: {
            "description": INVALID_CREDENTIALS.message,
        },
    },
)
def sign_in(body: SignInRequest) -> SignInResponse:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet.")


@router.post(
    "/sign-out",
    response_model=SignOutResponse,
    responses={
        SESSION_INVALID.status_code: {
            "description": SESSION_INVALID.message,
        },
    },
)
def sign_out(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> SignOutResponse:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet.")
