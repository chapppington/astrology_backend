"""update_enums_to_lowercase

Revision ID: 21463e1886e7
Revises: 62b16cf98f45
Create Date: 2025-08-05 15:01:47.788520

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '21463e1886e7'
down_revision: Union[str, Sequence[str], None] = '62b16cf98f45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
