"""Generated routers: one per architecture component that owns endpoints.

`current_organiser` is the one shared dependency every organiser-only route takes
(US-024.2, AC-065): a request without a bearer token, or whose token names a session
that was revoked by sign-out, has expired through inactivity, or belongs to a removed
account, is refused the same way, via SESSION_INVALID, so no caller can tell the cases
apart.
"""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session as DbSession

from app.auth import validate_session
from app.database import get_db
from app.errors import SESSION_INVALID
from app.models import User

_bearer = HTTPBearer(auto_error=False)


def current_organiser(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[DbSession, Depends(get_db)],
) -> User:
    """The signed-in organiser. Add `Depends(current_organiser)` to any organiser route."""
    if credentials is None:
        raise HTTPException(
            SESSION_INVALID.status_code,
            SESSION_INVALID.message,
            headers={"WWW-Authenticate": "Bearer"},
        )
    organiser = validate_session(db, credentials.credentials)
    if organiser is None:
        raise HTTPException(
            SESSION_INVALID.status_code,
            SESSION_INVALID.message,
            headers={"WWW-Authenticate": "Bearer"},
        )
    db.commit()
    return organiser
