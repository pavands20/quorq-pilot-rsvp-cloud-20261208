"""POST /auth/sign-up: create an organiser account and sign them in (US-001).

A stub: the request/response shape and the errors it can return are declared here so the
frontend's generated client and the integration tests can be built against them. Email
format (AC-004) and password length (AC-002) are enforced declaratively on
`SignUpRequest` (app/schemas.py); account creation, the duplicate-email check (AC-003)
and issuing the session are implemented in a later step, not here.
"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session as DbSession

from app.auth import USER_ROLE, create_session, find_user, hash_password
from app.database import get_db
from app.errors import EMAIL_ALREADY_REGISTERED
from app.models import User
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
def sign_up(body: SignUpRequest, db: Annotated[DbSession, Depends(get_db)]) -> SignUpResponse:
    email = body.email.strip()
    if find_user(db, email) is not None:
        raise HTTPException(EMAIL_ALREADY_REGISTERED.status_code, EMAIL_ALREADY_REGISTERED.message)
    organiser = User(
        id=str(uuid4()),
        email=email,
        # AC-064: only a salted hash is stored, never the plain text password.
        password_hash=hash_password(body.password),
        role=USER_ROLE,
    )
    db.add(organiser)
    db.flush()
    token = create_session(db, organiser)
    db.commit()
    return SignUpResponse(id=organiser.id, email=organiser.email, token=token)
