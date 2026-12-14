"""add table user

Revision ID: 9461a76c221b
Revises: 
Create Date: 2026-12-09 15:47:47.014552

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



revision: str = '9461a76c221b'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.String(), nullable=False),
    sa.Column('hashed_password', sa.String(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('email')
    )



def downgrade() -> None:
    """Downgrade schema."""

    op.drop_table('users')

