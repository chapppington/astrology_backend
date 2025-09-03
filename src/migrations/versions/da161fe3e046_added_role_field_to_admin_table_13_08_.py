"""added_role_field_to_admin_table_13_08_2025

Revision ID: da161fe3e046
Revises: b83fe8f563fa
Create Date: 2025-08-13 15:50:50.255103

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da161fe3e046'
down_revision: Union[str, Sequence[str], None] = 'b83fe8f563fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1) Create enum type first (idempotent on re-run)
    adminrole_enum = sa.Enum('ADMIN', 'PARTNER', name='adminrole')
    adminrole_enum.create(op.get_bind(), checkfirst=True)

    # 2) Add column as nullable initially so existing rows can be filled
    op.add_column('admins', sa.Column('role', adminrole_enum, nullable=True))

    # 3) Backfill existing rows with default value
    op.execute("UPDATE admins SET role = 'ADMIN'")

    # 4) Make column NOT NULL
    op.alter_column('admins', 'role', nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    # Drop column then enum type
    op.drop_column('admins', 'role')
    sa.Enum(name='adminrole').drop(op.get_bind(), checkfirst=True)
