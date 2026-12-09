"""Private named provider experiments; only owned text/demo inputs, normal accounting."""

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime
from time import perf_counter
from typing import Any
from uuid import uuid4

from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.errors import AppError
from app.core.provenance import content_hash, source_digest
from app.modules.diagnostics.prompt import SYSTEM_INSTRUCTION
from app.modules.diagnostics.schemas import DiagnosisDraft, DiagnosisQuery
from app.modules.diagnostics.service import DiagnosisService
from app.modules.generation.capability import ai_capability
from app.modules.generation.ports import (
    PROBE_JSON_SCHEMA,
    ConnectivityProvider,
    ConnectivityRequest,
    ProbeMode,
)
from app.modules.generation.repository import ExecutionRepository
from app.modules.generation.schemas import AIExecution, TokenUsage
from app.modules.players.repository import MatchRepository


def _inline_diagnosis_schema() -> dict[str, Any]:
    """Experiment only: expand this fixed acyclic schema's local refs, keep constraints."""
    schema = DiagnosisDraft.model_json_schema()
    definitions = schema.pop("$defs")

    def expand(value: Any) -> Any:
        if isinstance(value, dict):
            if "$ref" in value:
                return expand(definitions[value["$ref"].removeprefix("#/$defs/")])
            return {key: expand(item) for key, item in value.items()}
        if isinstance(value, list):
            return [expand(item) for item in value]
        return value

    result: dict[str, Any] = expand(schema)
    return result


class ProviderCheck:
    def __init__(
        self,
        matches: MatchRepository,
        executions: ExecutionRepository,
        provider: ConnectivityProvider,
        settings: Settings,
        lock: asyncio.Lock,
        demo_id: str,
        diagnosis: DiagnosisService,
    ):
        self.matches = matches
        self.executions = executions
        self.provider = provider
        self.settings = settings
        self.lock = lock
        self.demo_id = demo_id
        self.diagnosis = diagnosis

    def request(self, mode: ProbeMode) -> ConnectivityRequest:
        if not mode.startswith("diagnosis_"):
            return ConnectivityRequest(
                schema=None if mode == "plain" else PROBE_JSON_SCHEMA,
                max_output_tokens=self.settings.ai_max_output_tokens
                if mode == "json_large_output"
                else 64,
                generation_controls=mode in {"json_controls", "json_large_output"},
            )
        # Fixed fictional actor/filter. Never read personal conversations or retrieve new vectors.
        context = self.diagnosis.context(
            self.demo_id, DiagnosisQuery(limit=10, set_number=13, queue_id=1100)
        )
        text = context.payload
        if mode == "diagnosis_small":
            data = json.loads(text)
            data["evidence"] = [
                item
                for item in data["evidence"]
                if item["id"]
                in {"sample", "metric.average_placement", "metric.top_four_rate", "metric.win_rate"}
            ]
            text = json.dumps(data, ensure_ascii=False, sort_keys=True)
        spec = ConnectivityRequest(
            text=text,
            system=SYSTEM_INSTRUCTION,
            schema=PROBE_JSON_SCHEMA
            if mode == "diagnosis_status"
            else DiagnosisDraft.model_json_schema(),
            max_output_tokens=self.settings.ai_max_output_tokens,
            generation_controls=True,
        )
        if mode == "diagnosis_flat":
            return replace(spec, schema=_inline_diagnosis_schema())
        return (
            replace(spec, max_output_tokens=min(4096, spec.max_output_tokens))
            if mode == "diagnosis_short"
            else spec
        )

    async def run(self, session_hash: str, mode: ProbeMode = "plain") -> AIExecution:
        if not ai_capability(self.settings).enabled:
            raise AppError(503, "ai_unavailable", "A integração de IA não está habilitada.")
        if self.lock.locked():
            raise AppError(429, "ai_busy", "Já existe uma solicitação de IA em andamento.", 5)
        async with self.lock:
            player, _, _, _ = await run_in_threadpool(self.matches.load, self.demo_id)
            if player.source != "demo":
                raise AppError(403, "invalid_probe_actor", "O teste requer o perfil fictício.")
            spec = await run_in_threadpool(self.request, mode)
            execution = AIExecution(
                id=str(uuid4()),
                requested_model=self.settings.gemini_chat_model,
                actual_model=None,
                prompt_id="provider-connectivity-check",
                prompt_version="1.2.0",
                status="running",
                error_code=None,
                created_at=datetime.now(UTC),
                latency_ms=0,
                context_chars=len(spec.text),
                usage=TokenUsage(),
                finish_reason=None,
            )
            reservation = asyncio.create_task(
                run_in_threadpool(
                    self.executions.reserve,
                    self.demo_id,
                    execution,
                    self.settings,
                    session_hash=session_hash,
                    input_manifest={
                        "version": 1,
                        "kind": "named_demo_provider_check",
                        "context_hash": content_hash(spec.text),
                        "source_digest": source_digest(),
                        "instruction_hash": content_hash(spec.system),
                        "schema_hash": content_hash(spec.schema),
                        "recent": [],
                        "previous": [],
                        "tools": False,
                        "json_schema": spec.schema is not None,
                        "mode": mode,
                        "max_output_tokens": spec.max_output_tokens,
                        "generation_controls": spec.generation_controls,
                        "retrieval": False,
                    },
                )
            )
            try:
                await asyncio.shield(reservation)
            except asyncio.CancelledError:
                await asyncio.shield(reservation)
                execution.status = "failed"
                execution.error_code = "ai_probe_interrupted"
                await asyncio.shield(
                    run_in_threadpool(self.executions.complete, self.demo_id, execution)
                )
                raise
            started = perf_counter()
            retry_after = None
            try:
                async with asyncio.timeout(self.settings.ai_timeout_seconds):
                    result = await self.provider.probe(spec)
                execution.usage = result.usage
                execution.actual_model = result.actual_model
                execution.finish_reason = result.finish_reason
                expected = result.text.strip() == "OK"
                if spec.schema == PROBE_JSON_SCHEMA:
                    try:
                        expected = json.loads(result.text) == {"status": "OK"}
                    except ValueError:
                        expected = False
                elif spec.schema is not None:
                    try:
                        DiagnosisDraft.model_validate_json(result.text)
                        expected = True
                    except ValidationError:
                        expected = False
                expected = expected and result.finish_reason in {None, "STOP"}
                if not expected:
                    raise AppError(
                        502,
                        "ai_probe_unexpected_output",
                        "O provedor respondeu, mas não concluiu o teste mínimo esperado.",
                    )
                execution.status = "success"
            except asyncio.CancelledError:
                execution.status = "failed"
                execution.error_code = "ai_probe_interrupted"
                raise
            except AppError as error:
                execution.status = "failed"
                execution.error_code = error.code
                retry_after = error.retry_after
                raise
            except TimeoutError:
                execution.status = "failed"
                execution.error_code = "ai_timeout"
                raise AppError(
                    504, "ai_timeout", "O teste mínimo do Gemini excedeu o prazo."
                ) from None
            except Exception:
                execution.status = "failed"
                execution.error_code = "ai_probe_failed"
                raise AppError(
                    503, "ai_probe_failed", "O teste mínimo não pôde ser concluído."
                ) from None
            finally:
                execution.latency_ms = max(0, round((perf_counter() - started) * 1000))
                await asyncio.shield(
                    run_in_threadpool(
                        self.executions.complete, self.demo_id, execution, retry_after
                    )
                )
            return execution
