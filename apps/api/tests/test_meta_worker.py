"""Durability, single ownership, cooperative cancellation and cross-process pacing."""

import asyncio
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import func, select
from test_diagnosis import settings
from test_meta_reference import FakeMeta, collect
from test_meta_reference import reference as reference

from app.core.errors import AppError
from app.core.runtime import RuntimeLease
from app.infrastructure.database import Database, migrate
from app.modules.meta.models import MetaJobRow, MetaLobbyRow, MetaSnapshotRow, MetaSnapshotSourceRow
from app.modules.meta.repository import MetaRepository
from app.modules.meta.schemas import CollectionRequest, MetaQuery
from app.modules.meta.service import MetaService
from app.modules.meta.worker import MetaWorker
from app.modules.players.models import RiotRequestStateRow
from app.modules.players.pacing import RiotPacing


def test_queued_collection_survives_service_restart_and_does_not_run_in_api(reference):
    _, service, provider = reference
    service.settings.meta_execution_mode = "worker"

    async def run():
        state = await service.start(CollectionRequest(target_games=10, seed_count=2, set_number=13))
        assert state.status == "queued" and service.task is None and provider.calls == []
        jobs = service.jobs
        assert jobs.recent()[0].run_id == state.id
        with pytest.raises(AppError) as error:
            await service.start(CollectionRequest(target_games=10, seed_count=2, set_number=13))
        assert error.value.code == "meta_collection_busy"
        jobs.recover_interrupted()
        assert jobs.recent()[0].status == "queued"
        assert await MetaWorker(service).run_once()
        assert jobs.recent()[0].status == "complete"
        assert service.repository.load_run(state.id)[0].accepted == 10
        assert not await MetaWorker(service).run_once()

    asyncio.run(run())


def test_job_claim_recovery_pause_and_resume_keep_reserved_requests(reference):
    db, service, _ = reference
    service.settings.meta_execution_mode = "worker"

    async def run():
        state = await service.start(CollectionRequest(target_games=10, set_number=13))
        jobs = service.jobs
        job, _ = jobs.claim("old-worker")
        assert jobs.claim("other-worker") is None
        running, checkpoint = service.repository.load_run(state.id)
        running.status = "running"
        service.repository.save_run(running, checkpoint)
        service.repository.reserve_request(state.id)
        jobs.recover_interrupted()
        assert jobs.get(job.id).status == "paused"
        assert service.repository.load_run(state.id)[0].requests_reserved == 1
        with pytest.raises(AppError):
            jobs.finish(job.id, "old-worker", "complete")
        resumed = await service.resume(state.id)
        assert resumed.status == "queued" and resumed.requests_reserved == 1
        paused = await service.pause(state.id)
        assert paused.status == "paused"
        assert jobs.claim("new-worker") is None
        with db.sessions() as session:
            assert all(row.active_slot is None for row in session.scalars(select(MetaJobRow)))

    asyncio.run(run())


def test_cancelled_publication_preserves_previous_reference(reference):
    db, service, _ = reference
    collect(service)
    before = service.report(13, "14.24", MetaQuery(min_samples=1)).sample.snapshot_id
    service.settings.meta_execution_mode = "worker"
    job = service.jobs.enqueue("rebuild", {"set_number": 13, "patch": "14.24"})
    # Force a real recalculation rather than idempotent consumption of the current version.
    with db.sessions.begin() as session:
        row = session.get(MetaSnapshotRow, before)
        row.payload = {**row.payload, "materialization_version": 2}
    original = service.publisher.publish

    def cancel_before_publish(*args, **kwargs):
        service.jobs.cancel(job.id)
        return original(*args, **kwargs)

    with patch.object(service.publisher, "publish", side_effect=cancel_before_publish):
        asyncio.run(MetaWorker(service).run_once())
    assert service.jobs.get(job.id).status == "paused"
    assert service.report(13, "14.24", MetaQuery(min_samples=1)).sample.snapshot_id == before


def test_capacity_is_checked_before_enqueue_or_provider_call(reference):
    _, service, provider = reference
    service.settings.meta_execution_mode = "worker"
    with pytest.raises(AppError) as error:
        asyncio.run(service.start(CollectionRequest(target_games=1001, set_number=13)))
    assert error.value.code == "meta_capacity_limit"
    assert service.jobs.recent() == [] and provider.calls == []


def test_retention_cannot_remove_sources_of_a_published_reference(reference):
    db, service, _ = reference
    collect(service)
    with db.sessions.begin() as session:
        for source in session.scalars(select(MetaLobbyRow)):
            source.acquired_at = 1
    service.repository.source_capacity = 1
    service.repository.prune()
    with db.sessions() as session:
        assert session.scalar(select(func.count()).select_from(MetaLobbyRow)) == 10
        assert session.scalar(select(func.count()).select_from(MetaSnapshotSourceRow)) == 10


def test_actual_worker_launcher_and_isolated_verification_script(tmp_path):
    source, output = tmp_path / "source.db", tmp_path / "drill.db"
    db = Database("sqlite+pysqlite:///" + source.as_posix())
    migrate(db.engine)
    service = MetaService(
        MetaRepository(db),
        FakeMeta(),
        settings(enable_riot_integration=True, riot_api_key="owned-test-key"),
    )
    collect(service)
    db.close()
    root = Path(__file__).resolve().parents[3]
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/verify_meta_worker.py"),
            "--source",
            str(source),
            "--output",
            str(output),
        ],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["status"] == "passed" and report["provider_calls"] == 0
    assert report["games"] == 10 and report["original_tables_preserved"] == 21


def test_shared_pacing_persists_and_never_stores_key(tmp_path):
    url = "sqlite+pysqlite:///" + str(tmp_path / "pacing.db").replace("\\", "/")
    first, second = Database(url), Database(url)
    migrate(first.engine)
    try:
        secret = "owned-private-test-key"
        scope = RiotPacing.scope(secret, "americas")
        with patch("app.modules.players.pacing.time.time", return_value=1000):
            assert RiotPacing(first).reserve(scope, 1) == 0
            assert RiotPacing(second).reserve(scope, 1) == 1
            RiotPacing(first).observe(scope, 429, {"retry-after": "30"})
            with pytest.raises(AppError) as error:
                RiotPacing(second).ensure_open(scope)
            assert error.value.retry_after == 30
        with first.sessions() as session:
            row = session.get(RiotRequestStateRow, scope)
            assert secret not in row.key and len(row.key) == 64
        # API and worker can coexist; duplicate worker ownership is refused.
        api = RuntimeLease(first.engine)
        worker = RuntimeLease(second.engine, role="meta-worker")
        other = RuntimeLease(first.engine, role="meta-worker")
        api.acquire()
        worker.acquire()
        try:
            with pytest.raises(RuntimeError):
                other.acquire()
        finally:
            other.close()
            worker.close()
            api.close()
    finally:
        first.close()
        second.close()
