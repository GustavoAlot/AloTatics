from sqlalchemy import select

from app.core.errors import AppError
from app.core.observability import emit_event
from app.infrastructure.database import Database
from app.modules.diagnostics.models import AnalysisRow
from app.modules.diagnostics.schemas import DiagnosisReport
from app.modules.generation.models import AIExecutionRow


class AnalysisRepository:
    def __init__(self, database: Database):
        self.database = database

    def latest(self, player_id: str, fingerprint: str | None = None) -> DiagnosisReport | None:
        statement = select(AnalysisRow).where(AnalysisRow.player_id == player_id)
        if fingerprint is not None:
            statement = statement.where(AnalysisRow.context_hash == fingerprint)
        with self.database.sessions() as session:
            row = session.scalar(statement.order_by(AnalysisRow.created_at.desc()).limit(1))
            return DiagnosisReport.model_validate(row.payload) if row else None

    def save(self, report: DiagnosisReport, fingerprint: str) -> None:
        """Publish the validated report and its terminal execution in one transaction."""
        with self.database.sessions.begin() as session:
            execution = session.get(AIExecutionRow, report.execution.id)
            if execution is None or execution.player_id != report.player_id:
                raise AppError(
                    500, "ai_execution_missing", "Execução indisponível para publicação."
                )
            execution.payload = report.execution.model_dump(mode="json")
            session.add(
                AnalysisRow(
                    id=report.id,
                    execution_id=report.execution.id,
                    player_id=report.player_id,
                    context_hash=fingerprint,
                    created_at=report.created_at.timestamp(),
                    payload=report.model_dump(mode="json"),
                )
            )
        emit_event("analysis_published", execution_id=report.execution.id, report_id=report.id)
