"""POST /auth/sign-in: verify an organiser's credentials and start a session (US-002).

A stub: the request/response shape and the error it can return are declared here so the
frontend's generated client and the integration tests can be built against them. Verifying
the password, starting the server-side session and the generic-error behaviour that never
reveals whether the email exists (AC-006) are implemented in a later step, not here.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session as DbSession

from app.auth import create_session, find_user, revoke_session, verify_password
from app.database import get_db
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
def sign_in(body: SignInRequest, db: Annotated[DbSession, Depends(get_db)]) -> SignInResponse:
    # One generic error for a wrong password and an unregistered email alike (AC-006):
    # the response never reveals whether the email exists.
    organiser = find_user(db, body.email.strip())
    if organiser is None or not verify_password(body.password, organiser.password_hash or ""):
        # AC-006: one generic message for a wrong password and an unregistered email
        # alike, naming the credentials rather than either specific case.
        raise HTTPException(INVALID_CREDENTIALS.status_code, "Your credentials are incorrect.")
    token = create_session(db, organiser)
    db.commit()
    return SignInResponse(id=organiser.id, email=organiser.email, token=token)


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
    db: Annotated[DbSession, Depends(get_db)],
) -> SignOutResponse:
    if credentials is None:
        raise HTTPException(SESSION_INVALID.status_code, SESSION_INVALID.message)
    revoke_session(db, credentials.credentials)
    db.commit()
    return SignOutResponse()
