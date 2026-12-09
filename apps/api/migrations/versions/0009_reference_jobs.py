"""Durable private jobs, indexed reference reads and retained snapshot sources."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "meta_snapshots",
        sa.Column("state", sa.String(16), nullable=False, server_default="published"),
    )
    op.add_column("meta_stat_groups", sa.Column("composition_key", sa.String(64), nullable=True))
    op.add_column("meta_stat_groups", sa.Column("trait_id", sa.String(100), nullable=True))
    op.add_column("meta_stat_groups", sa.Column("unit_present", sa.Boolean(), nullable=True))
    groups = sa.table(
        "meta_stat_groups",
        sa.column("details", sa.JSON()),
        sa.column("composition_key", sa.String()),
        sa.column("trait_id", sa.String()),
        sa.column("unit_present", sa.Boolean()),
    )
    op.execute(
        groups.update().values(
            composition_key=groups.c.details["composition_key"].as_string(),
            trait_id=groups.c.details["trait"].as_string(),
            unit_present=groups.c.details["unit_present"].as_boolean(),
        )
    )
    for name, dimension in [
        ("character", "character_id"),
        ("core", "composition_key"),
        ("trait", "trait_id"),
    ]:
        op.create_index(
            f"ix_meta_group_{name}",
            "meta_stat_groups",
            ["snapshot_id", "view", "window", dimension, "count"],
        )
    op.create_index(
        "ix_meta_snapshot_state", "meta_snapshots", ["state", "set_number", "patch", "computed_at"]
    )
    op.create_table(
        "meta_candidates",
        sa.Column(
            "run_id",
            sa.String(36),
            sa.ForeignKey("meta_collection_runs.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("ordinal", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.String(64), nullable=False),
        sa.Column("source_key", sa.String(64), nullable=True),
        sa.Column("source_hash", sa.String(64), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.UniqueConstraint("run_id", "match_id", name="uq_meta_candidate_game"),
    )
    op.create_index("ix_meta_candidate_source", "meta_candidates", ["source_key", "status"])
    op.create_table(
        "meta_snapshot_sources",
        sa.Column(
            "snapshot_id",
            sa.String(64),
            sa.ForeignKey("meta_snapshots.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("source_key", sa.String(64), primary_key=True),
        sa.Column("source_hash", sa.String(64), nullable=False),
        sa.Column("played_at", sa.Float(), nullable=False),
    )
    op.create_index(
        "ix_meta_source_page", "meta_snapshot_sources", ["snapshot_id", "played_at", "source_key"]
    )
    op.create_index("ix_meta_source_key", "meta_snapshot_sources", ["source_key"])
    op.create_table(
        "meta_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("active_slot", sa.String(16), nullable=True, unique=True),
        sa.Column("run_id", sa.String(36), nullable=True),
        sa.Column("created_at", sa.Float(), nullable=False),
        sa.Column("updated_at", sa.Float(), nullable=False),
        sa.Column("claimed_by", sa.String(36), nullable=True),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("request", sa.JSON(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("error_code", sa.String(80), nullable=True),
    )
    op.create_index("ix_meta_job_claim", "meta_jobs", ["status", "created_at"])
    op.create_table(
        "riot_request_state",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_request_at", sa.Float(), nullable=False, server_default="0"),
        sa.Column("blocked_until", sa.Float(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    raise RuntimeError("Restore a reviewed backup rather than discarding job/source provenance.")
