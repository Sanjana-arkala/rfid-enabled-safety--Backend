"""add password hashing

Revision ID: f9eb80264320
Revises: 0b576ce9cc64
Create Date: 2026-05-18
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f9eb80264320"
down_revision: Union[str, Sequence[str], None] = "0b576ce9cc64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(), nullable=True),
    )

    op.execute(
        "UPDATE users SET password_hash = 'TEMP_PASSWORD_HASH' WHERE password_hash IS NULL"
    )

    op.alter_column(
        "users",
        "password_hash",
        nullable=False,
    )

    op.drop_column("users", "password")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column("password", sa.String(), nullable=True),
    )

    op.drop_column("users", "password_hash")