"""add patient role to users_role_valid check constraint

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-02

"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("users_role_valid", "users", type_="check")
    op.create_check_constraint(
        "users_role_valid", "users", "role IN ('admin', 'doctor', 'patient')"
    )


def downgrade() -> None:
    op.drop_constraint("users_role_valid", "users", type_="check")
    op.create_check_constraint(
        "users_role_valid", "users", "role IN ('admin', 'doctor')"
    )
