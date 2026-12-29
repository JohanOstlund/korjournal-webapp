"""Add is_admin field to User model

Revision ID: 001
Revises:
Create Date: 2025-10-12

"""
import logging

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = sa.inspect(op.get_bind())
    if not schema.has_table('users'):
        logging.getLogger("alembic.001").warning(
            "Databasen är tom (saknar tabellen users): inget uppgraderas.")
        return
    if any(k['name'] == 'is_admin' for k in schema.get_columns('users')):
        return
    # Add is_admin column to users table with default False
    op.add_column('users', sa.Column('is_admin', sa.Boolean(), nullable=False, server_default='0'))


def downgrade() -> None:
    # Remove is_admin column from users table
    op.drop_column('users', 'is_admin')
