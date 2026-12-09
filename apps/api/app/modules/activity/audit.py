"""Private lineage verification; no provider calls, identity output or model reasoning."""

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from app.core.provenance import content_hash, source_digest
from app.infrastructure.database import Database
from app.modules.analytics.service import calculate_metrics
from app.modules.diagnostics.models import AnalysisRow
from app.modules.diagnostics.schemas import DiagnosisReport, DiagnosisRetrieval
from app.modules.generation.models import AIExecutionRow
from app.modules.players.models import MatchRow
from app.modules.players.schemas import Match


class SnapshotReference(BaseModel):
    model_config = ConfigDict(extra="forbid")
    match_id: str = Field(min_length=1, max_length=100)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class InputManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1, le=2)
    interpretation_version: str
    source_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    context_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    instruction_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    schema_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    recent: list[SnapshotReference] = Field(max_length=50)
    previous: list[SnapshotReference] = Field(max_length=50)
    retrieval: DiagnosisRetrieval | None = None

    @model_validator(mode="after")
    def check_retrieval_version(self) -> "InputManifest":
        if self.version == 2 and self.retrieval is None:
            raise ValueError("Manifest v2 requires the actual retrieval record")
        return self


def verify_execution(database: Database, execution_id: str) -> dict[str, object]:
    with database.sessions() as session:
        execution = session.get(AIExecutionRow, execution_id)
        if execution is None:
            return {"status": "not_found"}
        if execution.input_manifest is None:
            return {"status": "legacy_without_manifest"}
        manifest = InputManifest.model_validate(execution.input_manifest)
        recent: list[Match] = []
        previous: list[Match] = []
        legacy = 0
        for references, matches in [(manifest.recent, recent), (manifest.previous, previous)]:
            for reference in references:
                row = session.get(MatchRow, (execution.player_id, reference.match_id))
                if row is None:
                    return {"status": "snapshot_missing"}
                match = Match.model_validate(row.payload)
                if content_hash(match.model_dump(mode="json")) != reference.sha256:
                    return {"status": "snapshot_mismatch"}
                legacy += int(row.acquired_at is None or row.normalization_version is None)
                matches.append(match)
        report_row = session.scalar(
            select(AnalysisRow).where(AnalysisRow.execution_id == execution_id)
        )
        metrics_match: bool | None = None
        if report_row is not None:
            report = DiagnosisReport.model_validate(report_row.payload)
            actual = calculate_metrics(recent)
            expected = {item.id: item for item in report.evidence}
            metrics_match = all(
                expected[f"metric.{name}"].data["value"] == getattr(actual, name)
                for name in ("average_placement", "top_four_rate", "win_rate")
            ) and report.sample_size == len(recent)
            comparison = expected.get("comparison")
            if comparison is not None:
                metrics_match = metrics_match and comparison.data["previous"] == (
                    calculate_metrics(previous).model_dump(mode="json")
                )
        return {
            "status": "verified" if metrics_match is not False else "metrics_mismatch",
            "recent_match_count": len(recent),
            "previous_match_count": len(previous),
            "source_matches_current": manifest.source_digest == source_digest(),
            "legacy_acquisition_records": legacy,
            "metrics_match": metrics_match,
        }
