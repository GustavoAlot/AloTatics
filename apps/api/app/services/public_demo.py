"""Public demo has a separate fixture-only DB and no live provider endpoints."""

from sqlalchemy import func, select

from app.integrations.demo import DemoMatchProvider
from app.repositories.database import (
    AIExecutionRow,
    AnalysisRow,
    CoachTurnRow,
    ConversationRow,
    Database,
    EmbeddingExecutionRow,
    EvaluationRunRow,
    PlayerRow,
    QueryEmbeddingRow,
)


def assert_public_database(database: Database) -> None:
    allowed = {player.id for player in DemoMatchProvider().players}
    with database.sessions() as session:
        for player in session.scalars(select(PlayerRow)):
            if player.source != "demo" or player.id not in allowed:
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
