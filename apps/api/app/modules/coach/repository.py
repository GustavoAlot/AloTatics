from sqlalchemy import func, select

from app.core.errors import AppError
from app.infrastructure.database import Database
from app.modules.coach.models import CoachTurnRow, ConversationRow
from app.modules.coach.schemas import CoachTurn, Conversation, ConversationDetail
from app.modules.generation.models import AIExecutionRow


class ConversationRepository:
    def __init__(self, database: Database):
        self.database = database

    def recover_interrupted(self) -> None:
        # Called once at startup, before serving requests (single-worker local mode).
        with self.database.sessions.begin() as session:
            for row in session.scalars(select(CoachTurnRow)):
                turn = CoachTurn.model_validate(row.payload)
                if turn.status != "running":
                    continue
                turn.status = "failed"
                turn.error_code = "coach_interrupted"
                turn.error_message = "O servidor reiniciou durante este envio. Crie um novo envio."
                for execution in turn.executions:
                    if execution.status == "running":
                        execution.status = "failed"
                        execution.error_code = "coach_interrupted"
                        recorded = session.get(AIExecutionRow, execution.id)
                        if recorded is not None:
                            recorded.payload = execution.model_dump(mode="json")
                row.payload = turn.model_dump(mode="json")

    def create(self, conversation: Conversation) -> Conversation:
        with self.database.sessions.begin() as session:
            count = (
                session.scalar(
                    select(func.count())
                    .select_from(ConversationRow)
                    .where(ConversationRow.player_id == conversation.player_id)
                )
                or 0
            )
            if count >= 50:
                raise AppError(
                    422, "coach_conversation_limit", "Limite de 50 conversas por perfil."
                )
            session.add(
                ConversationRow(
                    id=conversation.id,
                    player_id=conversation.player_id,
                    updated_at=conversation.updated_at.timestamp(),
                    payload=conversation.model_dump(mode="json"),
                )
            )
        return conversation

    def list(self, player_id: str) -> list[Conversation]:
        with self.database.sessions() as session:
            rows = session.scalars(
                select(ConversationRow)
                .where(ConversationRow.player_id == player_id)
                .order_by(ConversationRow.updated_at.desc())
                .limit(50)
            )
            return [Conversation.model_validate(row.payload) for row in rows]

    def detail(self, player_id: str, conversation_id: str) -> ConversationDetail:
        with self.database.sessions() as session:
            row = session.get(ConversationRow, conversation_id)
            if row is None or row.player_id != player_id:
                raise AppError(404, "coach_not_found", "Conversa não encontrada neste perfil.")
            turns = session.scalars(
                select(CoachTurnRow)
                .where(CoachTurnRow.conversation_id == conversation_id)
                .order_by(CoachTurnRow.created_at)
            )
            return ConversationDetail(
                conversation=Conversation.model_validate(row.payload),
                turns=[CoachTurn.model_validate(turn.payload) for turn in turns],
            )

    def save_turn(self, conversation: Conversation, turn: CoachTurn) -> None:
        with self.database.sessions.begin() as session:
            key = (conversation.id, str(turn.request_id))
            row = session.get(CoachTurnRow, key)
            if row is None:
                session.add(
                    CoachTurnRow(
                        conversation_id=conversation.id,
                        request_id=str(turn.request_id),
                        created_at=turn.created_at.timestamp(),
                        payload=turn.model_dump(mode="json"),
                    )
                )
            else:
                row.payload = turn.model_dump(mode="json")
            parent = session.get(ConversationRow, conversation.id)
            if parent is not None:
                parent.updated_at = conversation.updated_at.timestamp()
                parent.payload = conversation.model_dump(mode="json")
