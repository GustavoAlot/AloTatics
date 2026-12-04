"""Persist validated diagnostics and safe metadata for each reserved model request."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_executions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("player_id", sa.String(64), sa.ForeignKey("players.id"), nullable=False),
        sa.Column("created_at", sa.Float(), nullable=False),
        sa.Column("blocked_until", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_ai_executions_player_id", "ai_executions", ["player_id"])
    op.create_index("ix_ai_executions_created_at", "ai_executions", ["created_at"])
    op.create_table(
        "ai_analyses",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("player_id", sa.String(64), sa.ForeignKey("players.id"), nullable=False),
        sa.Column("context_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_ai_analyses_player_id", "ai_analyses", ["player_id"])
    op.create_index("ix_ai_analyses_context_hash", "ai_analyses", ["context_hash"])


def downgrade() -> None:
    op.drop_table("ai_analyses")
    op.drop_table("ai_executions")
