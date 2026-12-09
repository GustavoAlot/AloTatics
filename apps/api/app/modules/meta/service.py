"""Explicit bounded background collection; chat only reads published SQL aggregates."""

import asyncio
import json
import math
from collections.abc import Callable
from contextlib import suppress
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from time import perf_counter
from uuid import uuid4

from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.core.observability import emit_event
from app.core.provenance import content_hash
from app.modules.meta.aggregate import ALGORITHM
from app.modules.meta.jobs import MetaJobs
from app.modules.meta.ports import MetaDataProvider
from app.modules.meta.publisher import ReferencePublisher
from app.modules.meta.queries import MetaQueries
from app.modules.meta.repository import MetaRepository
from app.modules.meta.schemas import (
    CollectionRequest,
    CollectionState,
    MetaQuery,
    MetaReport,
    RebuildResult,
)
from app.modules.meta.sources import ReferenceSources, SourceScope
from app.modules.meta.streaming import PreparedReference
from app.modules.players.catalog import catalog_fingerprint
from app.modules.players.schemas import Match


class MetaService:
    def __init__(self, repository: MetaRepository, provider: MetaDataProvider, settings: Settings):
        self.repository = repository
        self.queries = MetaQueries(repository.database)
        self.sources = ReferenceSources(repository.database, settings.meta_source_batch_size)
        self.publisher = ReferencePublisher(repository.database)
        self.jobs = MetaJobs(repository.database)
        self.fence: Callable[[], None] | None = None
        repository.source_capacity = settings.meta_source_capacity
        self.provider = provider
        self.settings = settings
        self.task: asyncio.Task[None] | None = None
        self.active_run_id: str | None = None
        self.operation_lock = asyncio.Lock()
        self.rebuild_task: asyncio.Task[RebuildResult] | None = None

    def require_private_collection(self) -> None:
        if (
            self.settings.app_env == "production"
            or not self.settings.enable_riot_integration
            or not self.settings.riot_api_key.get_secret_value().strip()
        ):
            raise AppError(
                403, "meta_collection_disabled", "Habilite a integração Riot privada local."
            )

    async def start(self, query: CollectionRequest) -> CollectionState:
        if self.operation_lock.locked():
            raise AppError(
                409, "meta_collection_busy", "Uma operação da referência está em andamento."
            )
        async with self.operation_lock:
            return await self._start(query)

    async def _start(self, query: CollectionRequest) -> CollectionState:
        self.require_private_collection()
        self.require_capacity(query)
        if self.task is not None and not self.task.done():
            raise AppError(409, "meta_collection_busy", "Já existe uma coleta em andamento.")
        now = datetime.now(UTC)
        state = CollectionState(
            id=str(uuid4()),
            status="queued" if self.settings.meta_execution_mode == "worker" else "running",
            request=query,
            started_at=now,
            updated_at=now,
        )
        checkpoint = {
            "candidates": [],
            "accepted": [],
            "cursor": 0,
            "start_time": int((now - timedelta(days=query.lookback_days)).timestamp()),
            "end_time": int(now.timestamp()),
        }
        if self.settings.meta_execution_mode == "worker":
            await run_in_threadpool(self.jobs.enqueue, "collection", {}, state, checkpoint)
        else:
            await run_in_threadpool(self.repository.save_run, state, checkpoint)
            self.active_run_id = state.id
            self.task = asyncio.create_task(self.run(state.id))
        return state

    def require_capacity(self, query: CollectionRequest) -> None:
        limits = (
            query.target_games
            <= min(self.settings.meta_max_games_per_run, self.settings.meta_source_capacity),
            query.max_requests <= self.settings.meta_max_requests_per_run,
            query.seed_count <= self.settings.meta_max_seeds,
            query.history_pages_per_seed <= self.settings.meta_max_history_pages,
        )
        if not all(limits):
            raise AppError(
                422,
                "meta_capacity_limit",
                "A solicitação excede os limites locais configurados. "
                "A capacidade só muda por configuração explícita.",
            )

    async def resume(self, run_id: str) -> CollectionState:
        if self.operation_lock.locked():
            raise AppError(
                409, "meta_collection_busy", "Uma operação da referência está em andamento."
            )
        async with self.operation_lock:
            return await self._resume(run_id)

    async def _resume(self, run_id: str) -> CollectionState:
        self.require_private_collection()
        if self.task is not None and not self.task.done():
            raise AppError(409, "meta_collection_busy", "Já existe uma coleta em andamento.")
        state, checkpoint = await run_in_threadpool(self.repository.load_run, run_id)
        if state.status == "complete":
            return state
        self.require_capacity(state.request)
        if datetime.now(UTC).timestamp() - int(checkpoint["end_time"]) > 14 * 86400:
            raise AppError(409, "meta_expired_run", "Esta janela expirou. Inicie uma nova coleta.")
        if state.retry_at and state.retry_at > datetime.now(UTC):
            delay = math.ceil((state.retry_at - datetime.now(UTC)).total_seconds())
            raise AppError(
                429, "meta_cooldown", "Aguarde o intervalo da Riot antes de retomar.", delay
            )
        if state.requests_reserved >= state.request.max_requests:
            raise AppError(429, "meta_request_budget", "O orçamento desta coleta foi consumido.")
        state.status, state.error_code, state.retry_at = (
            "queued" if self.settings.meta_execution_mode == "worker" else "running",
            None,
            None,
        )
        if self.settings.meta_execution_mode == "worker":
            await run_in_threadpool(self.jobs.enqueue, "collection", {}, state, checkpoint)
            return state
        await run_in_threadpool(self.repository.save_run, state, checkpoint)
        self.active_run_id = state.id
        self.task = asyncio.create_task(self.run(state.id))
        return state

    async def pause(self, run_id: str) -> CollectionState:
        if self.settings.meta_execution_mode == "worker":
            job = await run_in_threadpool(self.jobs.cancel_run, run_id)
            if job and job.status == "running":
                raise AppError(
                    409,
                    "meta_pause_requested",
                    "Pausa solicitada. Aguarde o worker concluir a operação atual "
                    "e consulte o estado.",
                )
            return (await run_in_threadpool(self.repository.load_run, run_id))[0]
        if self.active_run_id == run_id:
            await self.close()
        return (await run_in_threadpool(self.repository.load_run, run_id))[0]

    async def close(self) -> None:
        if self.task is not None and not self.task.done():
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
        if self.rebuild_task is not None and not self.rebuild_task.done():
            await asyncio.shield(self.rebuild_task)

    async def rebuild(self, set_number: int, patch: str | None) -> RebuildResult:
        if self.settings.app_env == "production":
            raise AppError(
                403, "meta_collection_disabled", "Reprocessamento disponível apenas localmente."
            )
        if self.operation_lock.locked():
            raise AppError(
                409, "meta_collection_busy", "Uma operação da referência está em andamento."
            )
        async with self.operation_lock:
            if self.task is not None and not self.task.done():
                raise AppError(409, "meta_collection_busy", "Há uma coleta em andamento.")
            self.rebuild_task = asyncio.create_task(
                run_in_threadpool(self._rebuild, set_number, patch)
            )
            try:
                return await asyncio.shield(self.rebuild_task)
            except asyncio.CancelledError:
                await self.rebuild_task
                raise

    def _rebuild(self, set_number: int, patch: str | None) -> RebuildResult:
        started = perf_counter()
        previous, raw_patch, prior_lineage = self.sources.snapshot(set_number, patch)
        if (
            previous.materialization_version >= 4
            and previous.statistics_version >= 3
            and previous.algorithm == ALGORITHM
            and previous.catalog_hash == catalog_fingerprint()
        ):
            sample, count = self.repository.published(previous.snapshot_id)
        else:
            try:
                with PreparedReference(
                    max_rows=self.settings.meta_max_group_rows,
                    timeout_seconds=self.settings.meta_compute_seconds,
                    fence=self.fence,
                ) as prepared:
                    scope = SourceScope(previous.set_number, raw_patch, previous.game_count)
                    prepared.compute(
                        self.sources.games(snapshot_id=previous.snapshot_id, scope=scope),
                        previous.game_count,
                        previous.seeds_selected,
                    )
                    lineage: dict[str, object] = {"rebuilt_from": previous.snapshot_id}
                    if "collection" in prior_lineage:
                        lineage["collection"] = prior_lineage["collection"]
                    sample, count = self.publisher.publish(prepared, raw_patch, lineage, self.fence)
            except (TimeoutError, ValueError):
                raise AppError(
                    422,
                    "meta_statistics_limit",
                    "O reprocessamento excedeu os limites de execução ou agrupamento. "
                    "A referência anterior foi preservada.",
                ) from None
        duration_ms = round((perf_counter() - started) * 1000)
        emit_event("meta_rebuilt", games=sample.game_count, groups=count, duration_ms=duration_ms)
        return RebuildResult(sample=sample, group_count=count, duration_ms=duration_ms)

    async def run(self, run_id: str) -> None:
        state, checkpoint = await run_in_threadpool(self.repository.load_run, run_id)
        started = perf_counter()

        async def permit() -> None:
            if self.fence:
                await run_in_threadpool(self.fence)
            await run_in_threadpool(self.repository.reserve_request, run_id)

        try:
            async with asyncio.timeout(3600):
                if state.phase == "discovery":
                    seeds = (await self.provider.seeds(permit))[: state.request.seed_count]
                    if not seeds:
                        raise AppError(
                            502, "meta_empty_ladder", "O ranking não trouxe jogadores elegíveis."
                        )
                    histories: list[list[str]] = [[] for _ in seeds]
                    active = [True for _ in seeds]
                    for page in range(state.request.history_pages_per_seed):
                        for position, seed in enumerate(seeds):
                            if not active[position]:
                                continue
                            try:
                                found = await self.provider.match_ids(
                                    seed.puuid,
                                    checkpoint["start_time"],
                                    checkpoint["end_time"],
                                    permit,
                                    start=page * 100,
                                )
                            except AppError as error:
                                if error.status != 404:
                                    raise
                                found = []
                            histories[position].extend(found)
                            active[position] = len(found) == 100
                        if len(
                            {value for history in histories for value in history}
                        ) >= state.request.target_games or not any(active):
                            break
                    seen: set[str] = set()
                    candidates = []
                    # Round-robin avoids filling the target from just the first seed's history.
                    for index in range(100 * state.request.history_pages_per_seed):
                        for history in histories:
                            if index < len(history) and history[index] not in seen:
                                seen.add(history[index])
                                candidates.append(history[index])
                    candidates = candidates[: min(state.request.target_games * 3, 300000)]
                    checkpoint.update(
                        candidates=candidates,
                        cursor=0,
                        accepted=[],
                        selection_hash=content_hash(
                            [{"puuid": seed.puuid, "lp": seed.league_points} for seed in seeds]
                        ),
                    )
                    state.seeds_selected = len(seeds)
                    state.candidates = len(candidates)
                    state.phase = "collection"
                    await run_in_threadpool(
                        self.repository.save_candidates, state, checkpoint, candidates
                    )
                while (
                    checkpoint["cursor"]
                    < checkpoint.get("candidate_count", len(checkpoint.get("candidates", [])))
                    and state.accepted < state.request.target_games
                ):
                    match_id = await run_in_threadpool(
                        self.repository.next_candidate, state.id, checkpoint
                    )
                    lobby = await run_in_threadpool(self.repository.lobby, match_id)
                    reused = lobby is not None
                    if lobby is None:
                        try:
                            lobby = await self.provider.lobby(match_id, permit)
                        except AppError as error:
                            if error.status != 404:
                                raise
                    eligible = (
                        lobby is not None
                        and lobby.queue_id == 1100
                        and lobby.set_number == state.request.set_number
                        and (state.request.patch is None or lobby.patch == state.request.patch)
                        and checkpoint["start_time"]
                        <= lobby.played_at.timestamp()
                        <= checkpoint["end_time"]
                    )
                    previous_state = state.model_copy(deep=True)
                    if self.fence:
                        await run_in_threadpool(self.fence)
                    previous_checkpoint = deepcopy(checkpoint)
                    if eligible:
                        if checkpoint.get("candidate_format") != "table-v1":
                            checkpoint["accepted"].append(match_id)
                        state.accepted += 1
                        state.reused += int(reused)
                    else:
                        state.skipped += 1
                        lobby = None
                    state.examined += 1
                    checkpoint["cursor"] += 1
                    write = asyncio.create_task(
                        run_in_threadpool(
                            self.repository.checkpoint_game, state, checkpoint, match_id, lobby
                        )
                    )
                    try:
                        await asyncio.shield(write)
                    except asyncio.CancelledError:
                        try:
                            await write
                        except BaseException:
                            state, checkpoint = previous_state, previous_checkpoint
                            raise
                        raise
                    except BaseException:
                        state, checkpoint = previous_state, previous_checkpoint
                        raise
                state.phase = "publication"
                await run_in_threadpool(self.repository.save_run, state, checkpoint)
                state.snapshot_count = await run_in_threadpool(self._publish_run, state, checkpoint)
                await run_in_threadpool(self.repository.prune)
                state.status, state.phase = "complete", "done"
        except asyncio.CancelledError:
            state.status, state.error_code = "paused", "meta_interrupted"
            raise
        except Exception as error:
            state.status = "paused"
            state.error_code = (
                error.code if isinstance(error, AppError) else "meta_collection_failed"
            )
            if isinstance(error, AppError) and error.retry_after:
                state.retry_at = datetime.now(UTC) + timedelta(seconds=error.retry_after)
            if isinstance(error, TimeoutError):
                state.error_code = "meta_collection_timeout"
        finally:
            await asyncio.shield(run_in_threadpool(self.repository.save_run, state, checkpoint))
            emit_event(
                "meta_collection_finished",
                run_id=run_id,
                status=state.status,
                error_code=state.error_code,
                games=state.accepted,
                duration_ms=round((perf_counter() - started) * 1000),
            )

    def _publish_run(self, state: CollectionState, checkpoint: dict[str, object]) -> int:
        self.sources.link_legacy_run(state.id, checkpoint)
        scopes = self.sources.run_scopes(state.id)
        if sum(scope.count for scope in scopes) != state.accepted:
            raise AppError(
                409, "meta_source_expired", "A coleta não contém todos os lobbies aceitos."
            )
        for scope in scopes:
            with PreparedReference(
                max_rows=self.settings.meta_max_group_rows,
                timeout_seconds=self.settings.meta_compute_seconds,
                fence=self.fence,
            ) as prepared:
                prepared.compute(
                    self.sources.games(run_id=state.id, scope=scope),
                    scope.count,
                    state.seeds_selected,
                )
                self.publisher.publish(
                    prepared,
                    scope.patch,
                    {
                        "collection": {
                            "run_id": state.id,
                            "selection_hash": checkpoint.get("selection_hash"),
                            "request": state.request.model_dump(mode="json"),
                        }
                    },
                    self.fence,
                )
        return len(scopes)

    def report(self, set_number: int | None, patch: str | None, query: MetaQuery) -> MetaReport:
        return self.queries.report(set_number, patch, query)

    def tool_report(
        self,
        set_number: int | None,
        patch: str | None,
        query: MetaQuery,
        matches: list[Match] | None = None,
        snapshot_id: str | None = None,
    ) -> dict[str, object]:
        query = query.model_copy(update={"top_k": min(query.top_k, 3)})
        result = self.queries.report(set_number, patch, query, matches, snapshot_id)
        payload = dict(result.model_dump(mode="json"))
        groups = [group.model_dump(mode="json", exclude_none=True) for group in result.groups]
        payload["groups"] = groups
        payload["limitations"] = [
            "Amostra regional observacional; núcleos aproximados não identificam carry. "
            "Associação/variação não prova causalidade.",
            "Intervalo de média: aproximação por lobby com ≥30 jogos e variação; "
            "não corrige seleção nem múltiplas comparações.",
        ]
        if result.sample is not None:
            if query.strategy == "reroll":
                payload["limitations"].append(
                    "Candidatos a reroll por custo 1–3, três estrelas e itens registrados; "
                    "o quadro final não comprova slow roll nem o nível de rolagem."
                )
            if query.view in {"composition_roles", "champion_roles", "composition_balance"}:
                payload["limitations"].append(
                    "Papéis inferidos pelos itens; empates preservados. Não mede dano real "
                    "nem demonstra prioridade de equipamento."
                )
            if not result.sample.patch_known:
                payload["limitations"].append("Patch não identificado; não confirma o patch atual.")
            if result.sample.stale:
                payload["limitations"].append(
                    "Referência antiga; veja as datas dos jogos e do cálculo."
                )
        else:
            payload["limitations"] = result.limitations
        budget = 6500 if result.comparison is not None else 4200

        def size() -> int:
            return len(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

        if size() > budget and any(group.get("units") for group in groups):
            for group in groups:
                group.pop("units", None)
            payload["limitations"].append(
                "Exemplos de quadros omitidos pelo orçamento; métricas preservadas."
            )
        while groups and size() > budget:
            groups.pop()
        if len(groups) < len(result.groups):
            payload["limitations"].append("Lista limitada pelo orçamento de contexto.")
        if not groups and result.comparison is None and result.status == "ok":
            payload["status"], payload["reason"] = "no_evidence", "tool_output_limit"
        if size() > (6500 if result.comparison is not None else 4500):
            raise AppError(
                422, "meta_tool_context_limit", "Metadados excederam o limite desta consulta."
            )
        return payload
