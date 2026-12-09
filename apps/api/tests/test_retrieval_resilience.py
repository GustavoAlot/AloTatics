from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_knowledge import FakeEmbeddings, embedding_settings
from test_knowledge import knowledge_client as knowledge_client

from app.core.errors import AppError
from app.main import create_app
from app.modules.analytics.observations import select_query_units
from app.modules.knowledge.models import QueryEmbeddingRow
from app.modules.knowledge.queries import legacy_query_cache_key, normalize_query, query_cache_key
from app.modules.players.providers.demo import DemoMatchProvider
from app.modules.players.schemas import Unit


def test_equivalent_queries_reuse_one_actual_embedding(knowledge_client) -> None:
    client, provider = knowledge_client
    client.post("/api/knowledge/index")
    first = client.post("/api/knowledge/search", json={"query": "Slow roll"}).json()
    second = client.post("/api/knowledge/search", json={"query": "  SLOW\t  roll  "}).json()
    assert first["method"] == second["method"] == "semantic"
    assert not first["query_cached"] and second["query_cached"]
    assert len(provider.calls) == 2  # one index batch and one query, no hidden retry


def test_legacy_cache_alias_preserves_expiry(knowledge_client) -> None:
    client, provider = knowledge_client
    service = client.app.state.knowledge_service
    config = client.app.state.settings
    old = legacy_query_cache_key(
        "Slow roll", config.gemini_embedding_model, config.embedding_dimensions
    )
    new = query_cache_key("slow roll", config.gemini_embedding_model, config.embedding_dimensions)
    created = datetime.now(UTC).timestamp() - 3600
    with service.repository.database.sessions.begin() as session:
        session.add(QueryEmbeddingRow(id=old, created_at=created, embedding=[1.0] + [0.0] * 127))
    assert service.repository.query_vector(new, old) is not None
    with service.repository.database.sessions() as session:
        assert session.get(QueryEmbeddingRow, new).created_at == created
    assert provider.calls == []


def test_canonical_query_cache_survives_restart(tmp_path: Path) -> None:
    config = embedding_settings()
    config.database_url = SecretStr(
        f"sqlite+pysqlite:///{(tmp_path / 'query-cache.db').as_posix()}"
    )
    first, second = FakeEmbeddings(), FakeEmbeddings()
    for provider, query in [(first, "Slow roll"), (second, " SLOW  roll ")]:
        with TestClient(
            create_app(config, embedding_provider=provider),
            base_url="http://localhost",
            client=("127.0.0.1", 1),
        ) as client:
            if provider is first:
                assert client.post("/api/knowledge/index").json()["ready"]
            result = client.post("/api/knowledge/search", json={"query": query}).json()
            assert result["method"] == "semantic"
            assert result["query_cached"] is (provider is second)
    assert len(first.calls) == 2 and second.calls == []


@pytest.mark.parametrize(
    "left,right,equal",
    [
        (" AÇÃO  TFT ", "ação tft", True),
        ("cafe\u0301", "café", True),
        ("avó", "avô", False),
        ("2-1", "2-2", False),
        ("A B", "B A", False),
    ],
)
def test_normalization_preserves_meaningful_differences(left: str, right: str, equal: bool) -> None:
    assert (normalize_query(left) == normalize_query(right)) is equal


def test_provider_failure_returns_explicit_lexical_sources_and_keeps_failed_attempt(
    knowledge_client,
) -> None:
    client, provider = knowledge_client
    client.post("/api/knowledge/index")
    provider.failure = AppError(503, "embedding_provider_unavailable", "Controlled outage")
    result = client.post(
        "/api/knowledge/search",
        json={"query": "slow roll juros estabilização", "category": "strategy"},
    ).json()
    assert result["status"] == "ok" and result["method"] == "lexical"
    assert result["fallback_reason"] == "embedding_provider_unavailable"
    assert result["model"] is None and result["dimensions"] == 0
    assert all(hit["similarity"] is None and hit["lexical_score"] > 0 for hit in result["hits"])
    assert "slow-roll-and-stabilization" in [hit["document_id"] for hit in result["hits"]]
    assert client.get("/api/knowledge").json()["latest_execution"]["status"] == "failed"
    assert len(provider.calls) == 2


def test_official_note_is_locally_available_without_vectors_and_stays_in_its_set(
    knowledge_client,
) -> None:
    client, provider = knowledge_client
    query = {"query": "campeões desbloqueáveis missões prismáticas", "set_number": 19}
    result = client.post("/api/knowledge/search", json=query).json()
    assert result["method"] == "lexical" and result["status"] == "ok"
    assert result["hits"][0]["document_id"] == "official-set19-quests"
    assert result["hits"][0]["source_url"].startswith(
        "https://teamfighttactics.leagueoflegends.com/"
    )
    other = client.post("/api/knowledge/search", json={**query, "set_number": 13}).json()
    assert "official-set19-quests" not in [hit["document_id"] for hit in other["hits"]]
    irrelevant = client.post(
        "/api/knowledge/search", json={"query": "geologia vulcânica extraterrestre"}
    ).json()
    assert irrelevant["status"] == "no_evidence" and irrelevant["hits"] == []
    assert provider.calls == []


def test_unit_selection_uses_observed_equipment_and_stars_without_roles_or_rarity() -> None:
    match = DemoMatchProvider().matches["demo-luna"][0].model_copy(deep=True)
    match.units = [
        Unit(character_id="unitemized", tier=1, rarity=99),
        Unit(character_id="upgraded", tier=3, rarity=0),
        Unit(character_id="equipped", tier=2, rarity=0, item_ids=[1, 2, 3]),
    ]
    assert select_query_units([match], 2) == ["equipped", "upgraded"]
    match.units.reverse()
    assert select_query_units([match], 2) == ["equipped", "upgraded"]
