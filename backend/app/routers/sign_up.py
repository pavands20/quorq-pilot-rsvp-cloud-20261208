"""POST /auth/sign-up: create an organiser account and sign them in (US-001).

A stub: the request/response shape and the errors it can return are declared here so the
frontend's generated client and the integration tests can be built against them. Email
format (AC-004) and password length (AC-002) are enforced declaratively on
`SignUpRequest` (app/schemas.py); account creation, the duplicate-email check (AC-003)
and issuing the session are implemented in a later step, not here.
"""

from fastapi import APIRouter, HTTPException, status

from app.errors import EMAIL_ALREADY_REGISTERED
from app.schemas import SignUpRequest, SignUpResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/sign-up",
    response_model=SignUpResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        EMAIL_ALREADY_REGISTERED.status_code: {
            "description": EMAIL_ALREADY_REGISTERED.message,
        },
    },
)
def sign_up(body: SignUpRequest) -> SignUpResponse:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet.")
