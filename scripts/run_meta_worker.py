"""Run the separate private reference worker (META_EXECUTION_MODE=worker). No model calls."""

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))


async def run(once: bool) -> int:
    from app.core.config import Settings
    from app.core.observability import configure_logging, release_logging
    from app.core.runtime import RuntimeLease
    from app.infrastructure.database import Database, migrate
    from app.modules.meta.providers.riot import RiotMetaProvider
    from app.modules.meta.repository import MetaRepository
    from app.modules.meta.service import MetaService
    from app.modules.meta.worker import MetaWorker
    from app.modules.players.pacing import RiotPacing
    from app.modules.players.providers.riot import RiotClient

    settings = Settings()
    if settings.app_env == "production" or settings.meta_execution_mode != "worker":
        print(
            "Worker requires private development/test mode and META_EXECUTION_MODE=worker."
        )
        return 1
    database = Database(settings.resolved_database_url)
    log_path = settings.resolved_log_file
    log_settings = (
        settings.model_copy(
            update={"log_file": log_path.with_name("meta-worker.jsonl")}
        )
        if log_path
        else settings
    )
    handler = configure_logging(log_settings)
    lease = RuntimeLease(database.engine, role="meta-worker")
    client = None
    service = None
    try:
        lease.acquire()
        migrate(database.engine)
        client = RiotClient(settings, pacing=RiotPacing(database))
        service = MetaService(
            MetaRepository(database), RiotMetaProvider(client), settings
        )
        service.jobs.recover_interrupted()
        worker = MetaWorker(service)
        if once:
            await worker.run_once()
        else:
            print(
                "Private reference worker ready; waiting for explicit queued requests.",
                flush=True,
            )
            await worker.serve()
        return 0
    finally:
        if service:
            await service.close()
        if client:
            await client.close()
        lease.close()
        database.close()
        release_logging(handler)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        return asyncio.run(run(args.once))
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, SQLAlchemyError):
        print(
            "Worker stopped safely. Check configuration/database ownership; no automatic retry."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
