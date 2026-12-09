from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, select

from app.modules.meta.models import MetaSnapshotRow


def reference_statement(
    set_number: int | None, patch: str | None, snapshot_id: str | None = None
) -> Select[MetaSnapshotRow]:
    statement = select(MetaSnapshotRow).where(
        MetaSnapshotRow.state == "published",
        MetaSnapshotRow.computed_at >= (datetime.now(UTC) - timedelta(days=30)).timestamp(),
    )
    if set_number is not None:
        statement = statement.where(MetaSnapshotRow.set_number == set_number)
    if patch is not None:
        statement = statement.where(MetaSnapshotRow.patch == patch)
    if snapshot_id is not None:
        statement = statement.where(MetaSnapshotRow.id == snapshot_id)
    return statement.order_by(
        MetaSnapshotRow.payload["newest_game_at"].as_string().desc(),
        MetaSnapshotRow.computed_at.desc(),
    ).limit(1)
