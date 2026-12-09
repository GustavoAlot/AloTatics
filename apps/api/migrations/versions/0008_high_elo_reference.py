"""Bounded cohort collection checkpoints and atomically published aggregate snapshots."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "meta_collection_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("updated_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("checkpoint", sa.JSON(), nullable=False),
    )
    op.create_index("ix_meta_collection_runs_updated_at", "meta_collection_runs", ["updated_at"])
    op.create_table(
        "meta_lobbies",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("acquired_at", sa.Float(), nullable=False),
        sa.Column("played_at", sa.Float(), nullable=False),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("patch", sa.String(100), nullable=False),
        sa.Column("snapshot_hash", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_meta_lobby_scope", "meta_lobbies", ["set_number", "patch", "played_at"])
    op.create_table(
        "meta_snapshots",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("patch", sa.String(100), nullable=False),
        sa.Column("computed_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("lineage", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_meta_snapshot_scope", "meta_snapshots", ["set_number", "patch", "computed_at"]
    )
    op.create_table(
        "meta_stat_groups",
        sa.Column(
            "snapshot_id",
            sa.String(64),
            sa.ForeignKey("meta_snapshots.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("view", sa.String(20), primary_key=True),
        sa.Column("window", sa.String(10), primary_key=True),
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("character_id", sa.String(100), nullable=True),
        sa.Column("stars", sa.Integer(), nullable=False),
        sa.Column("cost", sa.Integer(), nullable=True),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("placement_sum", sa.Integer(), nullable=False),
        sa.Column("wins", sa.Integer(), nullable=False),
        sa.Column("top_four", sa.Integer(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
    )
    op.create_index(
        "ix_meta_group_query", "meta_stat_groups", ["snapshot_id", "view", "window", "count"]
    )


def downgrade() -> None:
    raise RuntimeError("Restore a reviewed backup rather than discarding reference observations.")
