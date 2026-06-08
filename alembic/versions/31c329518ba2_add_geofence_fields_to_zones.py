"""add geofence fields to zones

Revision ID: 31c329518ba2
Revises: 2edf13b902eb
Create Date: 2026-05-26 13:17:24.276620

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '31c329518ba2'
down_revision: Union[str, Sequence[str], None] = '2edf13b902eb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "zones",
        sa.Column(
            "geofence_type",
            sa.String(),
            nullable=False,
            server_default="rectangle",
        ),
    )
    op.add_column(
        "zones",
        sa.Column(
            "coordinates",
            sa.JSON(),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("zones", "coordinates")
    op.drop_column("zones", "geofence_type")
