"""Public demo has a separate fixture-only DB and no live provider endpoints."""

from sqlalchemy import func, select

from app.infrastructure.database import Database
from app.modules.activity.models import EvaluationRunRow
from app.modules.coach.models import CoachTurnRow, ConversationRow
from app.modules.diagnostics.models import AnalysisRow
from app.modules.generation.models import AIExecutionRow
from app.modules.knowledge.models import EmbeddingExecutionRow, QueryEmbeddingRow
from app.modules.players.models import PlayerRow


def assert_public_database(database: Database, allowed_demo_ids: frozenset[str]) -> None:
    with database.sessions() as session:
        for player in session.scalars(select(PlayerRow)):
            if player.source != "demo" or player.id not in allowed_demo_ids:
                raise ValueError("Public demo requires a clean fixture-only database")
        for table in [
            AIExecutionRow,
            AnalysisRow,
            CoachTurnRow,
            ConversationRow,
            EmbeddingExecutionRow,
            QueryEmbeddingRow,
            EvaluationRunRow,
        ]:
            if session.scalar(select(func.count()).select_from(table)):
                raise ValueError("Public demo database cannot contain private activity")
