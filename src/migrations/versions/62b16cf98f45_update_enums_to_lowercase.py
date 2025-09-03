"""update_enums_to_lowercase

Revision ID: 62b16cf98f45
Revises: d96a9efb01d3
Create Date: 2025-08-05 14:53:42.973434

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62b16cf98f45'
down_revision: Union[str, Sequence[str], None] = 'd96a9efb01d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
