"""Private conversation persistence and observable bounded coach turns."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "coach_conversations",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("player_id", sa.String(64), sa.ForeignKey("players.id"), nullable=False),
        sa.Column("updated_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_coach_conversations_player_id", "coach_conversations", ["player_id"])
    op.create_index("ix_coach_conversations_updated_at", "coach_conversations", ["updated_at"])
    op.create_table(
        "coach_turns",
        sa.Column(
            "conversation_id",
            sa.String(64),
            sa.ForeignKey("coach_conversations.id"),
            primary_key=True,
        ),
        sa.Column("request_id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.Float(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.create_index("ix_coach_turns_created_at", "coach_turns", ["created_at"])


def downgrade() -> None:
    op.drop_table("coach_turns")
    op.drop_table("coach_conversations")
