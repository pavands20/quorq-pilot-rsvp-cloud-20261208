"""SQLAlchemy models: one class per entity in the approved data model."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    """An organiser account (US-024: credentials kept only as a salted hash)."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)


class Session(Base):
    """A server-side organiser session (US-024: sessions can expire or be ended).

    `token` is the opaque value the client holds and sends back as a bearer token.
    `last_activity_at` slides forward on every accepted request, so an organiser who
    keeps using the app is not logged out; a session untouched past the inactivity
    window, revoked by sign-out (`revoked_at` set), or whose organiser account no
    longer exists is rejected (AC-065).
    """

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    # ON DELETE CASCADE: an account removed directly in the database (no removal
    # endpoint exists yet) takes its sessions with it, so a token issued to it finds
    # no row at all and is rejected like any other unknown token (AC-065), rather
    # than the removal itself failing on a foreign-key violation.
    organiser_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
