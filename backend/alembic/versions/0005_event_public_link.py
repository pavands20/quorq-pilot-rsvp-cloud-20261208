"""Adds `events.link_token`: a separate, high-entropy public link identifier
(US-008, AC-021, AC-022), distinct from the event's own id and not derived from it.

Existing rows (none in production yet, but any seeded in a dev database) are backfilled
with a freshly generated token so the column can be made non-nullable and unique in the
same migration.

Revision ID: 0005
Revises: 0004
"""

import secrets

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("link_token", sa.String(64), nullable=True))

    connection = op.get_bind()
    events = connection.execute(sa.text("SELECT id FROM events")).fetchall()
    for (event_id,) in events:
        connection.execute(
            sa.text("UPDATE events SET link_token = :token WHERE id = :id"),
            {"token": secrets.token_hex(16), "id": event_id},
        )

    op.alter_column("events", "link_token", nullable=False)
    op.create_unique_constraint("uq_events_link_token", "events", ["link_token"])
    op.create_index("ix_events_link_token", "events", ["link_token"])


def downgrade() -> None:
    op.drop_index("ix_events_link_token", table_name="events")
    op.drop_constraint("uq_events_link_token", "events", type_="unique")
    op.drop_column("events", "link_token")
