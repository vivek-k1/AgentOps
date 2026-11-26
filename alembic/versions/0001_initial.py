"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-19
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    from agentops.db.base import Base
    from agentops.db import models  # noqa: F401

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    from agentops.db.base import Base

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
