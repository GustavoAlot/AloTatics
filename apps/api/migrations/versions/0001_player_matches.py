"""Persist selected-player match snapshots without other lobby participants."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "players",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("puuid", sa.String(200), nullable=False),
        sa.Column("region", sa.String(8), nullable=False),
        sa.Column("game_name", sa.String(64), nullable=False),
        sa.Column("tag_line", sa.String(16), nullable=False),
        sa.Column("rank", sa.String(100), nullable=True),
        sa.Column("synced_at", sa.Float(), nullable=False),
        sa.Column("sync_limit", sa.Integer(), nullable=False),
    )
    op.create_index("ix_players_source", "players", ["source"])
    op.create_table(
        "player_matches",
        sa.Column("player_id", sa.String(64), sa.ForeignKey("players.id"), primary_key=True),
        sa.Column("match_id", sa.String(100), primary_key=True),
        sa.Column("played_at", sa.Float(), nullable=False),
        sa.Column("patch", sa.String(100), nullable=False),
        sa.Column("set_number", sa.Integer(), nullable=False),
        sa.Column("queue_id", sa.Integer(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_player_matches_played_at", "player_matches", ["played_at"])


def downgrade() -> None:
    op.drop_table("player_matches")
    op.drop_table("players")
