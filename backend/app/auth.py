"""Sign-in: an email and a password in, a bearer token out.

Part of the scaffold's test kit, so the seed script, the signed-in test client and the
smoke check have a real login from the first commit. The frontend and the API are on
different origins once deployed, so the token travels in the response body and comes back
as `Authorization: Bearer <token>`, never as a cookie.

JWT_SECRET_KEY signs the tokens. Without it (local runs, tests) a random key is made per
process, so tokens stop working on restart: fine anywhere except a deployed app, where the
platform always sets it.
"""

import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import uuid4

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_model import ApiModel
from app.database import get_db
from app.models import Session as SessionRecord
from app.models import User

ADMIN_ROLE = "admin"
USER_ROLE = "user"
TOKEN_LIFETIME = timedelta(hours=12)

# AC-065 / NFR-004: a session untouched this long is rejected as expired through
# inactivity. Each accepted request slides `last_activity_at` forward, so an organiser
# who keeps using the app is never logged out mid-session.
SESSION_INACTIVITY_WINDOW = timedelta(hours=2)

_ALGORITHM = "HS256"
_SECRET = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
_bearer = HTTPBearer(auto_error=False)
# The users table may come from the approved data model, so its key is read, not assumed:
# an integer key is made by the database, a text key here.
_KEY_COLUMN = User.__mapper__.primary_key[0]
_KEY = User.__mapper__.get_property_by_column(_KEY_COLUMN).key

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(ApiModel):
    email: str
    password: str


class LoginResponse(ApiModel):
    # "token", not "access_token": one word reads the same in camelCase, and it is a name
    # the platform's smoke check looks for.
    token: str


class CurrentUser(ApiModel):
    id: str
    email: str
    role: str


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:  # not a bcrypt hash
        return False


def find_user(session: Session, email: str) -> User | None:
    return session.scalars(select(User).where(User.email == email)).first()


def ensure_user(session: Session, *, email: str, password: str, role: str) -> bool:
    """Create the user unless one with this email exists. True when it was created."""
    if find_user(session, email) is not None:
        return False
    values: dict[str, Any] = {
        "email": email,
        "password_hash": hash_password(password),
        "role": role,
    }
    if _KEY_COLUMN.type.python_type is str:
        values[_KEY] = str(uuid4())
    session.add(User(**values))
    session.flush()
    return True


def issue_token(user: User) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(getattr(user, _KEY)),
        "role": user.role,
        "iat": now,
        "exp": now + TOKEN_LIFETIME,
    }
    return jwt.encode(claims, _SECRET, algorithm=_ALGORITHM)


def create_session(session: Session, user: User) -> str:
    """Starts a server-side session for `user` (AC-065) and returns its bearer token."""
    now = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    session.add(
        SessionRecord(
            id=str(uuid4()),
            organiser_id=getattr(user, _KEY),
            token=token,
            created_at=now,
            last_activity_at=now,
        )
    )
    session.flush()
    return token


def validate_session(session: Session, token: str) -> User | None:
    """The organiser a bearer token still grants access to, or None (AC-065).

    None when the token is unknown, was revoked by sign-out, has gone unused past
    `SESSION_INACTIVITY_WINDOW`, or belongs to an organiser account that no longer
    exists. A session that is still valid has its activity clock slid forward, so
    continued use never expires it mid-session.
    """
    record = session.scalars(select(SessionRecord).where(SessionRecord.token == token)).first()
    if record is None or record.revoked_at is not None:
        return None
    now = datetime.now(UTC)
    last_activity = record.last_activity_at
    if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=UTC)
    if now - last_activity > SESSION_INACTIVITY_WINDOW:
        return None
    user = session.get(User, record.organiser_id)
    if user is None:
        return None
    record.last_activity_at = now
    session.flush()
    return user


def revoke_session(session: Session, token: str) -> None:
    """Ends the session this token names (sign-out, AC-065). Silent when unknown."""
    record = session.scalars(select(SessionRecord).where(SessionRecord.token == token)).first()
    if record is not None and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        session.flush()


def _refused() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Sign in first.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[Session, Depends(get_db)],
) -> User:
    """The signed-in user. Add `Depends(current_user)` to any route that needs one.

    Accepts either kind of bearer token this scaffold issues: the JWT from
    `/auth/login` (decoded below) and the opaque, server-side session token from
    `/auth/sign-up` and `/auth/sign-in` (`validate_session`, checked when the token
    does not decode as a JWT at all), so a route guarded by this dependency works
    for whichever one a caller signed in with.
    """
    if credentials is None:
        raise _refused()
    try:
        claims = jwt.decode(credentials.credentials, _SECRET, algorithms=[_ALGORITHM])
        key = _KEY_COLUMN.type.python_type(claims["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        user = validate_session(session, credentials.credentials)
        if user is None:
            raise _refused() from None
        session.commit()
        return user
    user = session.get(User, key)
    if user is None:
        raise _refused()
    return user


@router.post("/login")
def login(body: LoginRequest, session: Annotated[Session, Depends(get_db)]) -> LoginResponse:
    user = find_user(session, body.email.strip())
    if user is None or not verify_password(body.password, user.password_hash or ""):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password.")
    return LoginResponse(token=issue_token(user))


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]) -> CurrentUser:
    return CurrentUser(id=str(getattr(user, _KEY)), email=user.email, role=user.role)
