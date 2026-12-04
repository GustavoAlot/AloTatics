"""Private execution manifests and acquisition provenance; legacy unknowns stay null."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ai_analyses", sa.Column("execution_id", sa.String(64), nullable=True))
    analyses = sa.table(
        "ai_analyses", sa.column("execution_id", sa.String(64)), sa.column("payload", sa.JSON())
    )
    op.get_bind().execute(
        analyses.update().values(execution_id=analyses.c.payload["execution"]["id"].as_string())
    )
    with op.batch_alter_table("ai_analyses") as batch:
        batch.create_foreign_key("fk_analysis_execution", "ai_executions", ["execution_id"], ["id"])
        batch.create_unique_constraint("uq_analysis_execution", ["execution_id"])
    op.add_column("player_matches", sa.Column("acquired_at", sa.Float(), nullable=True))
    op.add_column(
        "player_matches", sa.Column("normalization_version", sa.String(40), nullable=True)
    )
    op.add_column("player_matches", sa.Column("snapshot_hash", sa.String(64), nullable=True))
    op.add_column("ai_executions", sa.Column("request_id", sa.String(36), nullable=True))
    op.add_column("ai_executions", sa.Column("input_manifest", sa.JSON(), nullable=True))
    op.create_index("ix_ai_executions_request_id", "ai_executions", ["request_id"])


def downgrade() -> None:
    raise RuntimeError(
        "Use a reviewed backup to restore earlier schemas; do not discard audit data."
    )
