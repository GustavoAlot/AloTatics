"""Owned records verify export boundaries and a provider-free public runtime."""

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError
from test_meta_reference import collect
from test_meta_reference import reference as reference
from test_observed_patterns import acquisition, resolved

from app.core.errors import AppError
from app.infrastructure.database import Database
from app.modules.coach.models import CoachTurnRow
from app.modules.coach.repository import ConversationRepository
from app.modules.coach.schemas import CoachAnswer, CoachTurn, Conversation
from app.modules.demo.portfolio_app import create_portfolio_app, load_portfolio
from app.modules.demo.portfolio_export import export_portfolio
from app.modules.diagnostics.schemas import DiagnosisQuery
from app.modules.meta.models import MetaGroupRow
from app.modules.players.repository import MatchRepository


def owned_records(reference):
    database, service, _ = reference
    collect(service)
    owner = resolved()
    MatchRepository(database).save(owner, [acquisition().match], 20)
    repository = ConversationRepository(database)
    conversation = repository.create(
        Conversation(
            id="private-conversation",
            player_id=owner.profile.id,
            source="riot",
            title="Owned example",
            filters=DiagnosisQuery(set_number=13),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    answer = CoachAnswer(
        answer="Saved answer, exactly as originally generated.",
        evidence_status="grounded",
        evidence_ids=["tool.1"],
        suggested_exercise="",
        limitations=["Owned fixture only."],
    )
    for index, (status, response) in enumerate(
        [
            ("success", answer),
            ("failed", None),
            ("success", answer.model_copy(update={"answer_origin": "verified_reference"})),
            ("success", answer.model_copy(update={"evidence_status": "insufficient"})),
        ]
    ):
        repository.save_turn(
            conversation,
            CoachTurn(
                id=f"private-turn-{index}",
                request_id=uuid4(),
                message="What can this sample show?" if index == 0 else "Omitted private text",
                status=status,
                created_at=datetime.now(UTC),
                answer=response,
                error_code="private-provider-error" if index == 1 else None,
            ),
        )
    return database, owner.profile.id, conversation.id


def test_export_uses_only_selected_successful_projections_and_preserves_originals(
    reference, tmp_path
):
    source, player, conversation = owned_records(reference)
    with source.sessions() as session:
        before = [row.payload for row in session.scalars(select(CoachTurnRow))]
    directory = tmp_path / "public"
    manifest = export_portfolio(source, directory, player, [conversation], 13)
    assert manifest["game_count"] == 10 and manifest["board_count"] == 80
    assert manifest["turns"] == 1 and manifest["omitted_turns"] == 3
    serialized = (directory / "portfolio.json").read_text(encoding="utf-8")
    for private in (
        "private-puuid",
        "private-conversation",
        "private-turn",
        "BR1_123",
        "Omitted private text",
        "private-provider-error",
        "tool.1",
        "executions",
    ):
        assert private not in serialized
    archive, public_db = load_portfolio(directory)
    try:
        assert archive.matches[0].id == "recorded-001"
        assert archive.player.id == "portfolio-player" and archive.player.source == "riot"
        assert archive.conversations[0].turns[0].answer == before[0]["answer"]["answer"]
        with (
            pytest.raises(OperationalError, match="readonly"),
            public_db.engine.begin() as connection,
        ):
            connection.execute(text("DELETE FROM meta_stat_groups"))
    finally:
        public_db.close()
    with source.sessions() as session:
        assert [row.payload for row in session.scalars(select(CoachTurnRow))] == before
    with pytest.raises(ValueError, match="never overwrite"):
        export_portfolio(source, directory, player, [conversation], 13)
    with pytest.raises(AppError):
        export_portfolio(source, tmp_path / "wrong", "someone-else", [conversation], 13)


def test_public_runtime_has_bounded_reads_and_no_private_or_generation_routes(
    reference, tmp_path, monkeypatch
):
    source, player, conversation = owned_records(reference)
    directory = tmp_path / "public"
    export_portfolio(source, directory, player, [conversation], 13)
    # Even a developer shell with secrets cannot load/configure a provider here.
    monkeypatch.setenv("RIOT_API_KEY", "owned-secret-never-published")
    monkeypatch.setenv("GEMINI_API_KEY", "owned-secret-never-published")
    app = create_portfolio_app(directory, ["https://portfolio.example"])
    with TestClient(app, base_url="https://portfolio.example") as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/health/ready").json()["schema"] == "portfolio-v1"
        config = client.get("/api/config").json()
        assert config["portfolio"]["reference"]["game_count"] == 10
        assert config["ai"]["enabled"] is False and config["riot_enabled"] is False
        assert "owned-secret" not in json.dumps(config)
        dashboard = client.get("/api/players/portfolio-player/dashboard").json()
        assert dashboard["metrics"]["match_count"] == 1
        match = dashboard["matches"][0]
        assert client.get(f"/api/players/portfolio-player/matches/{match['id']}").status_code == 200
        assert client.get(f"/api/players/{player}/dashboard").status_code == 404
        statistics = client.get("/api/portfolio/meta?min_samples=10").json()
        assert statistics["sample"]["game_count"] == 10
        assert len(statistics["groups"]) <= 8
        assert client.get("/api/portfolio/meta?min_samples=1").status_code == 422
        assert client.get("/api/portfolio/meta?view=sql").status_code == 422
        assert client.get("/api/portfolio/meta?view=traits&character_id=zoe").status_code == 422
        assert client.get("/api/players/portfolio-player/dashboard?limit=1000").status_code == 422
        assert client.get("/api/portfolio/conversations").json()[0]["turns"][0]["answer"]
        for route in ("/api/lab", "/api/knowledge", "/api/internal/meta/collection"):
            assert client.get(route).status_code == 404
        for route in (
            "/api/players/sync",
            "/api/players/portfolio-player/diagnosis",
            "/api/players/portfolio-player/conversations",
            "/api/portfolio/meta",
        ):
            assert client.post(route, json={}).status_code in {404, 405}
        allowed = client.get("/api/config", headers={"Origin": "https://portfolio.example"})
        assert allowed.headers["Access-Control-Allow-Origin"] == "https://portfolio.example"
        foreign = client.get("/api/config", headers={"Origin": "https://other.example"})
        assert "Access-Control-Allow-Origin" not in foreign.headers


def test_public_dashboard_accepts_browser_serialized_numeric_filters(reference, tmp_path):
    source, player, conversation = owned_records(reference)
    directory = tmp_path / "public"
    export_portfolio(source, directory, player, [conversation], 13)
    app = create_portfolio_app(directory, ["https://portfolio.example"])
    recorded = acquisition().match
    with TestClient(app, base_url="https://portfolio.example") as client:
        for limit in (10, 20, 50):
            for queue in (1090, 1100):
                for scope in ({}, {"set_number": 13}, {"patch": recorded.patch}):
                    response = client.get(
                        "/api/players/portfolio-player/dashboard",
                        params={"limit": limit, "queue_id": queue, **scope},
                    )
                    assert response.status_code == 200, response.text
                    data = response.json()
                    expected = 1 if queue == recorded.queue_id else 0
                    assert data["metrics"]["match_count"] == expected
                    assert len(data["matches"]) == expected
                    assert data["stored_matches"] == 1
        other_set = client.get(
            "/api/players/portfolio-player/dashboard",
            params={"limit": 20, "queue_id": 1100, "set_number": 99},
        )
        assert other_set.status_code == 200
        assert other_set.json()["matches"] == []


def test_public_dashboard_still_rejects_unsupported_or_malformed_numeric_filters(
    reference, tmp_path
):
    source, player, conversation = owned_records(reference)
    directory = tmp_path / "public"
    export_portfolio(source, directory, player, [conversation], 13)
    app = create_portfolio_app(directory, ["https://portfolio.example"])
    with TestClient(app, base_url="https://portfolio.example") as client:
        for invalid in (
            {"limit": 0},
            {"limit": 9},
            {"limit": 11},
            {"limit": 21},
            {"limit": 51},
            {"limit": 1000},
            {"limit": "twenty"},
            {"limit": "20.5"},
            {"queue_id": 1160},
            {"queue_id": "ranked"},
            {"queue_id": "1100.5"},
            {"set_number": 0},
            {"set_number": 101},
        ):
            response = client.get(
                "/api/players/portfolio-player/dashboard",
                params={"limit": 20, "queue_id": 1100, **invalid},
            )
            assert response.status_code == 422, (invalid, response.text)
            assert response.json()["error"]["code"] == "invalid_filter"


def test_modified_or_private_reference_artifact_is_rejected(reference, tmp_path):
    source, player, conversation = owned_records(reference)
    directory = tmp_path / "public"
    export_portfolio(source, directory, player, [conversation], 13)
    with (directory / "portfolio.json").open("a", encoding="utf-8") as stream:
        stream.write(" ")
    with pytest.raises(ValueError, match="checksum"):
        load_portfolio(directory)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["portfolio.json"] = hashlib.sha256(
        (directory / "portfolio.json").read_bytes()
    ).hexdigest()
    with sqlite3.connect(directory / "reference.sqlite") as connection:
        connection.execute("CREATE TABLE private_history (secret TEXT)")
    manifest["files"]["reference.sqlite"] = hashlib.sha256(
        (directory / "reference.sqlite").read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="only published aggregates"):
        load_portfolio(directory)


def test_read_only_export_source_includes_committed_wal_records(tmp_path):
    path = tmp_path / "source.db"
    source = Database(f"sqlite+pysqlite:///{path.as_posix()}")
    try:
        with source.engine.begin() as connection:
            connection.execute(text("CREATE TABLE owned (value INTEGER)"))
            connection.execute(text("INSERT INTO owned VALUES (42)"))
        reader = Database(f"sqlite+pysqlite:///{path.as_posix()}", read_only=True)
        try:
            with reader.engine.connect() as connection:
                assert connection.scalar(text("SELECT value FROM owned")) == 42
        finally:
            reader.close()
    finally:
        source.close()


def test_unreviewed_nested_reference_fields_cannot_enter_a_public_export(reference, tmp_path):
    source, player, conversation = owned_records(reference)
    with source.sessions.begin() as session:
        group = session.scalar(select(MetaGroupRow).limit(1))
        group.details = {**group.details, "private_seed": "must-remain-private"}
    directory = tmp_path / "refused"
    with pytest.raises(ValueError, match="Unreviewed aggregate"):
        export_portfolio(source, directory, player, [conversation], 13)
    assert not (directory / "manifest.json").exists()
