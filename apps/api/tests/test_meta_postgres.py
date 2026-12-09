"""Optional actual PostgreSQL reference SQL and worker coordination. Uses only owned rows."""

import os
from uuid import uuid4

import pytest
from sqlalchemy import delete
from test_meta_streaming import source_games

from app.infrastructure.database import Database, migrate
from app.modules.meta.jobs import MetaJobs
from app.modules.meta.models import MetaJobRow, MetaSnapshotRow
from app.modules.meta.publisher import ReferencePublisher
from app.modules.meta.queries import MetaQueries
from app.modules.meta.schemas import MetaQuery
from app.modules.meta.streaming import PreparedReference
from app.modules.players.models import RiotRequestStateRow
from app.modules.players.pacing import RiotPacing


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="No PostgreSQL test server configured"
)
def test_postgresql_reference_filters_json_statistics_and_job_claims():
    database = Database(os.environ["TEST_DATABASE_URL"])
    migrate(database.engine)
    snapshot_id = None
    job_id = None
    scope = RiotPacing.scope("owned-postgres-" + str(uuid4()), "americas")
    try:
        with PreparedReference() as prepared:
            prepared.compute(source_games(35), 35, 2)
            sample, _ = ReferencePublisher(database).publish(prepared, "14.24", {})
            snapshot_id = sample.snapshot_id
        queries = MetaQueries(database)
        for query in [
            MetaQuery(view="builds", min_samples=1, min_item_records=2),
            MetaQuery(view="traits", sort="bottom_two_rate", min_samples=1),
            MetaQuery(view="composition_units", min_samples=1),
            MetaQuery(sort="improvement", min_samples=1),
        ]:
            result = queries.report(13, "14.24", query, snapshot_id=snapshot_id)
            assert result.status == "ok" and result.groups
            assert result.groups[0].statistics.contributing_games > 0
        jobs = MetaJobs(database)
        job = jobs.enqueue("rebuild", {"set_number": 13, "patch": "14.24"})
        job_id = job.id
        claimed, _ = jobs.claim("owned-worker")
        assert claimed.id == job.id
        assert jobs.claim("other-worker") is None
        jobs.finish(job.id, "owned-worker", "complete")
        pacing = RiotPacing(database)
        assert pacing.reserve(scope, 1) == 0
        assert pacing.reserve(scope, 1) > 0
        pacing.observe(scope, 200, {"x-app-rate-limit": "1:1", "x-app-rate-limit-count": "1:1"})
        with database.sessions() as session:
            assert session.get(RiotRequestStateRow, scope).blocked_until > 0
    finally:
        with database.sessions.begin() as session:
            if snapshot_id:
                session.execute(delete(MetaSnapshotRow).where(MetaSnapshotRow.id == snapshot_id))
            if job_id:
                session.execute(delete(MetaJobRow).where(MetaJobRow.id == job_id))
            session.execute(delete(RiotRequestStateRow).where(RiotRequestStateRow.key == scope))
        database.close()
