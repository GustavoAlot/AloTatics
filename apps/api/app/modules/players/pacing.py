"""Conservative per-key/region pacing shared by the API and private collector worker."""

import hashlib
import math
import time
from collections.abc import Mapping

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.errors import AppError
from app.core.http import retry_seconds
from app.infrastructure.database import Database
from app.modules.players.models import RiotRequestStateRow


class RiotPacing:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def scope(key: str, region: str) -> str:
        return hashlib.sha256((key + "\0" + region).encode()).hexdigest()

    def reserve(self, scope: str, interval: float) -> float:
        for attempt in range(10):
            try:
                with self.database.sessions.begin() as session:
                    now = time.time()
                    row = session.get(RiotRequestStateRow, scope)
                    if row is None:
                        session.add(
                            RiotRequestStateRow(
                                key=scope,
                                revision=1,
                                next_request_at=now + interval,
                                blocked_until=0,
                            )
                        )
                        session.flush()
                        return 0
                    if row.blocked_until > now:
                        raise AppError(
                            429,
                            "riot_rate_limited",
                            "Aguarde o intervalo compartilhado da Riot.",
                            math.ceil(row.blocked_until - now),
                        )
                    slot = max(now, row.next_request_at)
                    if slot - now > 120:
                        raise AppError(
                            429,
                            "riot_rate_limited",
                            "A fila local de consultas à Riot está ocupada.",
                            math.ceil(slot - now),
                        )
                    claimed = session.scalar(
                        update(RiotRequestStateRow)
                        .where(
                            RiotRequestStateRow.key == scope,
                            RiotRequestStateRow.revision == row.revision,
                        )
                        .values(revision=row.revision + 1, next_request_at=slot + interval)
                        .returning(RiotRequestStateRow.key)
                    )
                    if claimed is not None:
                        return max(0, slot - now)
            except IntegrityError:
                pass
            except OperationalError as error:
                if self.database.engine.dialect.name != "sqlite" or not any(
                    value in str(error).lower() for value in ("locked", "busy")
                ):
                    raise
            time.sleep(min(0.05, 0.005 * (attempt + 1)))
        raise AppError(503, "riot_pacing_busy", "A coordenação das consultas está ocupada.")

    def ensure_open(self, scope: str) -> None:
        with self.database.sessions() as session:
            row = session.get(RiotRequestStateRow, scope)
            remaining = row.blocked_until - time.time() if row else 0
            if remaining > 0:
                raise AppError(
                    429,
                    "riot_rate_limited",
                    "Aguarde o intervalo compartilhado da Riot.",
                    math.ceil(remaining),
                )

    def observe(self, scope: str, status: int, headers: Mapping[str, str]) -> None:
        delay = 0.0
        if status == 429 or (status >= 500 and "retry-after" in headers):
            delay = float(retry_seconds(headers.get("retry-after")))
        for prefix in ("x-app-rate-limit", "x-method-rate-limit"):
            try:
                limits = {
                    float(period): int(limit)
                    for limit, period in (
                        value.split(":") for value in headers.get(prefix, "").split(",") if value
                    )
                }
                counts = {
                    float(period): int(count)
                    for count, period in (
                        value.split(":")
                        for value in headers.get(prefix + "-count", "").split(",")
                        if value
                    )
                }
                for period, limit in limits.items():
                    if math.isfinite(period) and period > 0 and counts.get(period, 0) >= limit:
                        delay = max(delay, period)
            except (ValueError, OverflowError):
                continue
        if not delay:
            return
        with self.database.sessions.begin() as session:
            until = time.time() + delay
            session.execute(
                update(RiotRequestStateRow)
                .where(RiotRequestStateRow.key == scope, RiotRequestStateRow.blocked_until < until)
                .values(blocked_until=until, revision=RiotRequestStateRow.revision + 1)
            )
