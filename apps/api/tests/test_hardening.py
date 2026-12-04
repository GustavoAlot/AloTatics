import asyncio
import json
import subprocess
import sys
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from scripts.backup_db import create_backup, restore_backup, verify_backup
from sqlalchemy import event, text
from sqlalchemy.exc import IntegrityError
from test_diagnosis import FakeProvider, seed, settings

from app.core.observability import configure_logging, emit_event, release_logging
from app.core.runtime import RuntimeLease
from app.infrastructure.database import Database, migrate
from app.main import create_app
from app.modules.activity.audit import verify_execution
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.generation.models import AIExecutionRow
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.players.models import MatchRow
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.repository import MatchRepository
from app.modules.players.schemas import ResolvedPlayer


def execution() -> AIExecution:
    return AIExecution(
        id=str(uuid4()),
        requested_model="gemini-test",
        actual_model=None,
        prompt_id="player-diagnosis",
        prompt_version="test",
        status="running",
        error_code=None,
        created_at=datetime.now(UTC),
        latency_ms=0,
        context_chars=0,
        usage=TokenUsage(),
        finish_reason=None,
    )


def test_sqlite_enforces_foreign_keys_on_all_connections(tmp_path: Path) -> None:
    db = Database(f"sqlite+pysqlite:///{(tmp_path / 'integrity.db').as_posix()}")
    migrate(db.engine)
    with db.engine.connect() as first, db.engine.connect() as second:
        assert first.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert second.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    with pytest.raises(IntegrityError), db.sessions.begin() as session:
        session.add(
            AIExecutionRow(
                id="orphan", player_id="absent", created_at=0, blocked_until=0, payload={}
            )
        )
    db.close()
    reopened = Database(f"sqlite+pysqlite:///{(tmp_path / 'integrity.db').as_posix()}")
    with reopened.engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        assert connection.scalar(text("SELECT count(*) FROM ai_executions")) == 0
    reopened.close()


def test_report_write_failure_preserves_previous_and_records_failure() -> None:
    provider = FakeProvider()
    app = create_app(settings(), ai_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        route = f"/api/players/{player}/diagnosis"
        previous = client.post(route, json={}).json()["report"]

        def reject_report(*args: object) -> None:
            statement = args[2]
            if isinstance(statement, str) and statement.startswith("INSERT INTO ai_analyses"):
                raise RuntimeError("injected write failure")

        event.listen(app.state.database.engine, "before_cursor_execute", reject_report)
        result = client.post(route, json={"refresh": True})
        event.remove(app.state.database.engine, "before_cursor_execute", reject_report)
        assert result.status_code == 503
        assert result.json()["error"]["code"] == "ai_publication_failed"
        state = client.get(route).json()
        assert state["report"]["id"] == previous["id"]
        assert state["latest_execution"]["status"] == "failed"
        assert state["latest_execution"]["usage"]["total_tokens"] == 150
        assert (
            len(provider.calls) == 2
        )  # One original generation, one failed publication; no repair.
        with app.state.database.engine.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM ai_analyses")) == 1
            assert connection.scalar(text("SELECT count(*) FROM ai_executions")) == 2


def test_cancelled_diagnosis_is_terminal_and_not_replayed() -> None:
    provider = FakeProvider()
    provider.delay = 30
    app = create_app(settings(), ai_provider=provider)

    async def run() -> None:
        async with app.router.lifespan_context(app):
            demo = DemoMatchProvider()
            profile = demo.players[0]
            app.state.repository.save(
                ResolvedPlayer(profile=profile, puuid="test"), demo.matches[profile.id], 20
            )
            task = asyncio.create_task(
                app.state.diagnosis_service.generate(profile.id, DiagnosisQuery())
            )
            for _ in range(200):
                if provider.calls:
                    break
                await asyncio.sleep(0.01)
            assert provider.calls
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            state = app.state.diagnosis_service.state(profile.id, DiagnosisQuery())
            assert state.latest_execution.status == "failed"
            assert state.latest_execution.error_code == "ai_interrupted"
            assert state.report is None
            assert len(provider.calls) == 1

    asyncio.run(run())


@pytest.mark.parametrize("phase", ["reservation", "publication"])
def test_cancellation_at_write_boundaries_settles_atomic_state(phase: str) -> None:
    provider = FakeProvider()
    app = create_app(settings(), ai_provider=provider)
    entered, release = threading.Event(), threading.Event()

    def delay_write(*args: object) -> None:
        statement = args[2]
        table = "ai_executions" if phase == "reservation" else "ai_analyses"
        if isinstance(statement, str) and statement.startswith(f"INSERT INTO {table}"):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test write deadline")

    async def run() -> None:
        async with app.router.lifespan_context(app):
            demo = DemoMatchProvider()
            profile = demo.players[0]
            app.state.repository.save(
                ResolvedPlayer(profile=profile, puuid="test"), demo.matches[profile.id], 20
            )
            event.listen(app.state.database.engine, "before_cursor_execute", delay_write)
            task = asyncio.create_task(
                app.state.diagnosis_service.generate(profile.id, DiagnosisQuery())
            )
            try:
                for _ in range(300):
                    if entered.is_set():
                        break
                    await asyncio.sleep(0.01)
                assert entered.is_set()
                task.cancel()
                release.set()
                with pytest.raises(asyncio.CancelledError):
                    await task
            finally:
                release.set()
                event.remove(app.state.database.engine, "before_cursor_execute", delay_write)
            state = app.state.diagnosis_service.state(profile.id, DiagnosisQuery())
            if phase == "reservation":
                assert state.latest_execution.status == "failed"
                assert state.report is None
                assert provider.calls == []
            else:
                assert state.latest_execution.status == "success"
                assert state.report.execution.status == "success"
                assert len(provider.calls) == 1

    asyncio.run(run())


def test_startup_reconciles_abandoned_diagnostic_without_a_model_call(tmp_path: Path) -> None:
    url = f"sqlite+pysqlite:///{(tmp_path / 'recovery.db').as_posix()}"
    app = create_app(
        settings().model_copy(update={"database_url": SecretStr(url)}), ai_provider=FakeProvider()
    )
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        app.state.diagnosis_service.executions.reserve(player, execution(), app.state.settings)
    provider = FakeProvider()
    restarted = create_app(
        settings().model_copy(update={"database_url": SecretStr(url)}), ai_provider=provider
    )
    with TestClient(restarted) as client:
        result = client.get(f"/api/players/{player}/diagnosis").json()
        assert result["latest_execution"]["error_code"] == "ai_interrupted"
        assert result["latest_execution"]["status"] == "failed"
        assert provider.calls == []


def test_input_lineage_survives_new_imports_and_detects_tampering() -> None:
    provider = FakeProvider()
    app = create_app(settings(), ai_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        response = client.post(f"/api/players/{player}/diagnosis", json={"limit": 10})
        report = response.json()["report"]
        identifier = report["execution"]["id"]
        db = app.state.database
        with db.sessions() as session:
            row = session.get(AIExecutionRow, identifier)
            assert row.input_manifest is not None
            references = row.input_manifest["recent"] + row.input_manifest["previous"]
            assert len(references) == 20
            assert all(item["match_id"] not in provider.calls[0] for item in references)
        demo = DemoMatchProvider()
        newer = demo.matches[player][0].model_copy(
            update={
                "id": "new-after-report",
                "played_at": datetime.now(UTC) + timedelta(days=1),
            }
        )
        app.state.repository.save(
            ResolvedPlayer(profile=demo.players[0], puuid="test"), [newer], 20
        )
        audit = verify_execution(db, identifier)
        assert audit["status"] == "verified"
        assert audit["recent_match_count"] == audit["previous_match_count"] == 10
        assert audit["metrics_match"] is True
        with db.sessions.begin() as session:
            row = session.get(MatchRow, (player, references[0]["match_id"]))
            row.payload = {**row.payload, "placement": 8 if row.payload["placement"] != 8 else 1}
        assert verify_execution(db, identifier)["status"] == "snapshot_mismatch"


def test_request_log_correlates_to_execution_without_identity(tmp_path: Path) -> None:
    path = tmp_path / "requests.jsonl"
    provider = FakeProvider()
    app = create_app(settings(log_file=path), ai_provider=provider)
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 123)) as client:
        player = seed(client)
        response = client.post(f"/api/players/{player}/diagnosis", json={})
        identifier = response.json()["report"]["execution"]["id"]
        request_id = response.headers["X-Request-ID"]
        with app.state.database.sessions() as session:
            assert session.get(AIExecutionRow, identifier).request_id == request_id
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    completed = [
        line
        for line in lines
        if line["event"] == "request_completed" and line["request_id"] == request_id
    ][0]
    assert completed["execution_ids"] == [identifier]
    assert completed["route"] == "/api/players/{player_id}/diagnosis"
    assert completed["timestamp"]
    contents = path.read_text(encoding="utf-8")
    assert "unit-test-secret" not in contents
    assert "Luna" not in contents
    assert "evidence" not in contents


def test_log_retention_is_bounded_and_json_parseable(tmp_path: Path) -> None:
    path = tmp_path / "bounded.jsonl"
    handler = configure_logging(settings(log_file=path, log_max_bytes=100_000, log_backup_count=2))
    try:
        for _ in range(200):
            emit_event("rotation_probe", padding="x" * 2000)
    finally:
        release_logging(handler)
    paths = list(tmp_path.glob("bounded.jsonl*"))
    assert len(paths) == 3
    assert all(item.stat().st_size <= 103_000 for item in paths)
    for item in paths:
        assert all(
            json.loads(line)["event"] == "rotation_probe"
            for line in item.read_text(encoding="utf-8").splitlines()
        )


def test_runtime_lease_blocks_other_processes_and_releases(tmp_path: Path) -> None:
    url = f"sqlite+pysqlite:///{(tmp_path / 'lease.db').as_posix()}"
    database = Database(url)
    lease = RuntimeLease(database.engine)
    lease.acquire()
    code = """import sys
from app.core.runtime import RuntimeLease
from app.infrastructure.database import Database
db=Database(sys.argv[1]);lease=RuntimeLease(db.engine)
try:
    lease.acquire();print('acquired')
except RuntimeError:
    print('blocked')
finally:
    lease.close();db.close()
"""
    assert (
        subprocess.check_output([sys.executable, "-c", code, url], timeout=10).strip() == b"blocked"
    )
    lease.close()
    assert (
        subprocess.check_output([sys.executable, "-c", code, url], timeout=10).strip()
        == b"acquired"
    )
    database.close()


def test_backup_restore_verifies_data_and_never_overwrites(tmp_path: Path) -> None:
    source, backup, restored = [
        tmp_path / name for name in ("source.db", "backup.db", "restored.db")
    ]
    db = Database(f"sqlite+pysqlite:///{source.as_posix()}")
    migrate(db.engine)
    demo = DemoMatchProvider()
    MatchRepository(db).save(
        ResolvedPlayer(profile=demo.players[0], puuid="test"), demo.matches["demo-luna"], 20
    )
    db.close()
    snapshot = create_backup(source, backup)
    assert verify_backup(backup) == snapshot
    result = restore_backup(backup, restored)
    assert result["rows"] == snapshot["rows"]
    assert result["rows"]["player_matches"] == 20
    before = source.read_bytes()
    with pytest.raises(ValueError):
        restore_backup(backup, source)
    assert source.read_bytes() == before
    with backup.open("ab") as stream:
        stream.write(b"corrupted")
    with pytest.raises(ValueError, match="checksum"):
        verify_backup(backup)


def test_readiness_rejects_an_outdated_schema_without_provider_calls() -> None:
    provider = FakeProvider()
    app = create_app(settings(), ai_provider=provider)
    with TestClient(app) as client:
        assert client.get("/health/ready").status_code == 200
        with app.state.database.engine.begin() as connection:
            connection.execute(text("UPDATE alembic_version SET version_num='old'"))
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert provider.calls == []
