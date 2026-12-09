"""Reaffirms the indexed lookup the public event page relies on (US-025, AC-066).

`events.link_token` already carries a unique index from 0005_event_public_link (the
public page's only lookup key), so this migration adds nothing new to a database
built from these migrations in order. It exists so the index this story depends on is
asserted explicitly here too, and a database that for any reason lost that index (for
example one hand-rolled before 0005 existed) gets it back without error: `IF NOT
EXISTS` makes the statement a no-op when the index is already there.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute(sa.text("CREATE INDEX IF NOT EXISTS ix_events_link_token ON events (link_token)"))


def downgrade() -> None:
    # 0005 owns this index: downgrading past this revision alone leaves it in place.
    pass
