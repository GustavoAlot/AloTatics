"""Explicit allowlist export; original records are read, never edited or deleted."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import insert, select

from app.infrastructure.database import Database
from app.modules.coach.repository import ConversationRepository
from app.modules.demo.portfolio_schemas import (
    PortfolioArchive,
    PublishedConversation,
    PublishedDiagnosis,
    PublishedFinding,
    PublishedInsight,
    PublishedRecommendation,
    PublishedTurn,
)
from app.modules.diagnostics.repository import AnalysisRepository
from app.modules.meta.models import MetaGroupRow, MetaSnapshotRow
from app.modules.meta.schemas import GroupStatistics, ReferenceSample
from app.modules.meta.scopes import reference_statement
from app.modules.players.repository import MatchRepository

PUBLIC_DETAIL_KEYS = frozenset(
    {
        "character_id",
        "composition_key",
        "composition_label",
        "contest_size",
        "cost",
        "equipment_balance",
        "item_ids",
        "item_names",
        "label",
        "role",
        "stars",
        "statistics",
        "trait",
        "trait_tier",
        "trait_units",
        "unit_present",
        "units",
    }
)


def export_portfolio(
    source: Database,
    output: Path,
    player_id: str,
    conversation_ids: list[str],
    set_number: int,
) -> dict[str, object]:
    """Create a NEW directory with a public projection and aggregate-only reference DB."""
    if not 1 <= len(set(conversation_ids)) == len(conversation_ids) <= 2:
        raise ValueError("Select one or two distinct conversations explicitly")
    output = output.resolve()
    if output.exists():
        raise ValueError("Choose a new output directory; exports never overwrite files")
    profile, matches, synced_at, _ = MatchRepository(source).load(player_id)
    if profile.source != "riot":
        raise ValueError("Select the explicitly authorized real profile")
    public_player = profile.model_copy(update={"id": "portfolio-player"})
    public_matches = [
        match.model_copy(update={"id": f"recorded-{index:03d}"})
        for index, match in enumerate(matches[:200], 1)
    ]
    examples = []
    omitted = 0
    conversations = ConversationRepository(source)
    for index, identifier in enumerate(conversation_ids, 1):
        detail = conversations.detail(player_id, identifier)
        included = [
            turn
            for turn in detail.turns
            if turn.status == "success"
            and turn.answer is not None
            and turn.answer.answer_origin == "model"
            and turn.answer.evidence_status == "grounded"
        ][:8]
        omitted += len(detail.turns) - len(included)
        if not included:
            raise ValueError("Selected conversation has no eligible saved model answers")
        examples.append(
            PublishedConversation(
                id=f"example-{index}",
                title=included[0].message[:100],
                filters=detail.conversation.filters,
                turns=[
                    PublishedTurn(
                        created_at=turn.created_at,
                        question=turn.message,
                        answer=turn.answer.answer,
                        suggested_exercise=turn.answer.suggested_exercise,
                        meta_reference=turn.answer.meta_reference,
                    )
                    for turn in included
                    if turn.answer is not None
                ],
            )
        )
    report = AnalysisRepository(source).latest(player_id)
    insight = None
    if report is not None:
        diagnosis = report.diagnosis
        insight = PublishedInsight(
            created_at=report.created_at,
            source="riot",
            sample_size=report.sample_size,
            filters=report.filters,
            diagnosis=PublishedDiagnosis.model_validate(
                {
                    "summary": diagnosis.summary,
                    **{
                        name: [
                            PublishedFinding(title=item.title, description=item.description)
                            for item in getattr(diagnosis, name)
                        ]
                        for name in ("strengths", "weaknesses", "observations", "hypotheses")
                    },
                    "recommendations": [
                        PublishedRecommendation(title=item.title, action=item.action)
                        for item in diagnosis.recommendations
                    ],
                    "limitations": diagnosis.limitations,
                }
            ),
            meta_reference=report.meta_reference,
        )
    with source.sessions() as session:
        snapshot = session.scalar(reference_statement(set_number, None, None))
        if snapshot is None:
            raise ValueError("No published compatible statistical reference")
        sample = ReferenceSample.model_validate(snapshot.payload)
        archive = PortfolioArchive(
            exported_at=datetime.now(UTC),
            player=public_player,
            synced_at=synced_at,
            matches=public_matches,
            reference=sample,
            insight=insight,
            conversations=examples,
        )
        if re.search(
            r"RGAPI-[A-Za-z0-9-]{15,}|AIza[A-Za-z0-9_-]{20,}|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
            archive.model_dump_json(),
        ):
            raise ValueError("Public text may contain a credential/email; review another excerpt")
        output.mkdir(parents=True, exist_ok=False)
        target = Database(f"sqlite+pysqlite:///{(output / 'reference.sqlite').as_posix()}")
        count = 0
        try:
            tables = [
                MetaSnapshotRow.metadata.tables["meta_snapshots"],
                MetaGroupRow.metadata.tables["meta_stat_groups"],
            ]
            MetaSnapshotRow.metadata.create_all(target.engine, tables=tables)
            with target.engine.begin() as destination:
                destination.execute(
                    insert(MetaSnapshotRow),
                    {
                        "id": snapshot.id,
                        "state": "published",
                        "set_number": snapshot.set_number,
                        "patch": snapshot.patch,
                        "computed_at": snapshot.computed_at,
                        "payload": snapshot.payload,
                        # Seeds, collection checkpoints and source keys stay private.
                        "lineage": {},
                    },
                )
                rows = session.execute(
                    select(MetaGroupRow.__table__).where(MetaGroupRow.snapshot_id == snapshot.id)
                ).mappings()
                for batch in rows.partitions(1000):
                    for row in batch:
                        if set(row["details"]) - PUBLIC_DETAIL_KEYS:
                            raise ValueError("Unreviewed aggregate detail fields; export refused")
                        GroupStatistics.model_validate(row["details"]["statistics"])
                    destination.execute(insert(MetaGroupRow), [dict(row) for row in batch])
                    count += len(batch)
            with target.engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
                connection.exec_driver_sql("PRAGMA journal_mode=DELETE")
        finally:
            target.close()
    archive_path = output / "portfolio.json"
    archive_path.write_text(archive.model_dump_json(indent=2), encoding="utf-8")
    hashes = {}
    for name in ("portfolio.json", "reference.sqlite"):
        with (output / name).open("rb") as stream:
            hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest: dict[str, object] = {
        "schema_version": 1,
        "exported_at": archive.exported_at.isoformat(),
        "game_count": sample.game_count,
        "board_count": sample.board_count,
        "group_rows": count,
        "matches": len(public_matches),
        "conversations": len(examples),
        "turns": sum(len(item.turns) for item in examples),
        "omitted_turns": omitted,
        "insight_recorded_at": insight.created_at.isoformat() if insight else None,
        "files": hashes,
    }
    # A manifest is the publication marker; incomplete exports are never served.
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
