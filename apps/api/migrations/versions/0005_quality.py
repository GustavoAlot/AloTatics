"""Persistent anonymous-session reservations and actual offline evaluation results."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ai_executions", sa.Column("session_hash", sa.String(64), nullable=True))
    op.create_index("ix_ai_executions_session_hash", "ai_executions", ["session_hash"])
    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("created_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_evaluation_runs_created_at", "evaluation_runs", ["created_at"])


def downgrade() -> None:
    op.drop_table("evaluation_runs")
    op.drop_index("ix_ai_executions_session_hash", table_name="ai_executions")
    op.drop_column("ai_executions", "session_hash")
