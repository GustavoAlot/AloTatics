from sqlalchemy import JSON, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database import Base


class ConversationRow(Base):
    __tablename__ = "coach_conversations"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    player_id: Mapped[str] = mapped_column(ForeignKey("players.id"), index=True)
    updated_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)


class CoachTurnRow(Base):
    __tablename__ = "coach_turns"
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("coach_conversations.id"), primary_key=True
    )
    request_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[float] = mapped_column(Float, index=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
