from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b9389ebd7b50"

down_revision: Union[str, Sequence[str], None] = "59c708949460"

branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rfid_readers",
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.add_column(
        "rfid_readers",
        sa.Column(
            "health_status",
            sa.String(),
            nullable=True,
        ),
    )

    op.execute(
        "UPDATE rfid_readers SET health_status = 'online'"
    )


def downgrade() -> None:
    op.drop_column(
        "rfid_readers",
        "health_status",
    )

    op.drop_column(
        "rfid_readers",
        "last_seen_at",
    )