"""merge reader health heads

Revision ID: 2edf13b902eb
Revises: 53a5a57a66ff, b9389ebd7b50
Create Date: 2026-05-20 10:06:56.186385

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2edf13b902eb'
down_revision: Union[str, Sequence[str], None] = ('53a5a57a66ff', 'b9389ebd7b50')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
