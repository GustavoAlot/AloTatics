"""Bounded identity-free final lobbies and actual rank observations."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "collected_lobbies",
        sa.Column("source_match_key", sa.String(64), primary_key=True),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("played_at", sa.Float(), nullable=False),
        sa.Column("acquired_at", sa.Float(), nullable=False),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("queue_id", sa.Integer(), nullable=False),
        sa.Column("patch", sa.String(100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("snapshot_hash", sa.String(64), nullable=False),
        sa.Column("normalization_version", sa.String(40), nullable=False),
    )
    op.create_index(
        "ix_lobby_scope", "collected_lobbies", ["source", "set_number", "queue_id", "patch"]
    )
    op.create_index("ix_collected_lobbies_acquired_at", "collected_lobbies", ["acquired_at"])
    op.create_table(
        "rank_observations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("player_id", sa.String(64), sa.ForeignKey("players.id"), nullable=False),
        sa.Column("observed_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.UniqueConstraint("player_id", "observed_at", name="uq_rank_observation"),
    )
    op.create_index("ix_rank_observations_player_id", "rank_observations", ["player_id"])


def downgrade() -> None:
    raise RuntimeError("Restore a reviewed backup rather than discarding observations.")
