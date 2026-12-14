"""create links table

Revision ID: eee0975fbbdb
Revises: 9461a76c221b
Create Date: 2026-12-09 16:16:20.004377

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



revision: str = 'eee0975fbbdb'
down_revision: Union[str, Sequence[str], None] = '9461a76c221b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table('links',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('original_url', sa.String(), nullable=False),
    sa.Column('short_code', sa.String(), nullable=False),
    sa.Column('clicks_count', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_links_short_code'), 'links', ['short_code'], unique=True)



def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(op.f('ix_links_short_code'), table_name='links')
    op.drop_table('links')

