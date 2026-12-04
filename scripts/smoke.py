"""Check real local HTTP responses. Does not execute JavaScript or replace browser QA."""

import argparse
import json
import re
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--web-url", default="http://127.0.0.1:3000")
parser.add_argument("--api-url", default="http://127.0.0.1:8000")
parser.add_argument(
    "--origin", help="Configured browser origin, if different from the web URL"
)
args = parser.parse_args()
origin = args.origin or args.web_url

for route, marker in [
    ("/", "O próximo nível"),
    ("/overview", "Seu jogo, em perspectiva."),
    ("/history", "Cada partida, em detalhes."),
    ("/insights", "Descubra onde você pode melhorar."),
    ("/coach", "Uma pergunta, um próximo passo."),
    ("/knowledge", "Referências"),
    ("/privacy", "Dados e privacidade."),
]:
    with urlopen(f"{args.web_url}{route}", timeout=10) as response:
        body = response.read().decode("utf-8")
        assert response.status == 200, f"Unexpected status for {route}"
        assert 'lang="pt-BR"' in body, f"Missing Portuguese language on {route}"
        assert marker in body, f"Missing expected page content on {route}"
        assert "AloTactics" in body, f"Missing product identity on {route}"
        if route not in {"/", "/privacy"}:
            assert body.count('role="combobox"') == 1, route
            assert 'href="/lab"' not in body and 'href="/settings"' not in body
        if route == "/":
            assets = re.findall(r'(?:href|src)="(/_next/static/[^\"]+)"', body)
            for suffix in (".css", ".js"):
                asset = next(path for path in assets if path.endswith(suffix))
                with urlopen(urljoin(args.web_url, asset), timeout=10) as resource:
                    assert resource.status == 200
                    assert len(resource.read()) > 0
                    print(f"PASS web {suffix}: generated asset served")
        print(
            f"PASS web {route}: HTTP 200, Portuguese document and expected page content"
        )

for route in ("/lab", "/settings"):
    try:
        with urlopen(f"{args.web_url}{route}", timeout=10):
            raise AssertionError(f"Retired developer page is still available: {route}")
    except HTTPError as error:
        assert error.code == 404, route
print("PASS retired developer pages return 404")

with urlopen(f"{args.web_url}/icon.svg", timeout=10) as response:
    assert response.status == 200
    assert "<svg" in response.read().decode("utf-8")
    print("PASS web /icon.svg: SVG asset served")

try:
    urlopen(f"{args.web_url}/not-a-real-page", timeout=10)
except HTTPError as error:
    assert error.code == 404
    print("PASS web missing route: HTTP 404")
else:
    raise AssertionError("Missing route should return HTTP 404")

request = Request(f"{args.api_url}/health", headers={"Origin": origin})
with urlopen(request, timeout=10) as response:
    health = json.load(response)
    assert response.status == 200
    assert health["status"] == "ok" and health["phase"] == 5
    assert health["data_provider"] in {"demo", "riot"}
    assert response.headers["Access-Control-Allow-Origin"] == origin
    assert response.headers["X-Request-ID"]
    print("PASS api /health: HTTP 200, expected contract, CORS and request ID")

with urlopen(f"{args.api_url}/api/config", timeout=10) as response:
    configuration = json.load(response)
profile = configuration["demo_players"][0]
payload = {
    "provider": "demo",
    "game_name": profile["game_name"],
    "tag_line": profile["tag_line"],
    "region": "BR1",
    "limit": 20,
}
request = Request(
    f"{args.api_url}/api/players/sync",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json", "Origin": origin},
    method="POST",
)
with urlopen(request, timeout=30) as response:
    synced = json.load(response)
player_id = synced["player"]["id"]
with urlopen(
    f"{args.api_url}/api/players/{player_id}/dashboard?limit=20", timeout=10
) as response:
    dashboard = json.load(response)
assert dashboard["player"]["source"] == "demo"
assert dashboard["metrics"]["match_count"] == 20
assert sum(dashboard["distribution"]) == 20
placements = [match["placement"] for match in dashboard["matches"]]
assert dashboard["metrics"]["average_placement"] == round(sum(placements) / 20, 2)
match_id = dashboard["matches"][0]["id"]
with urlopen(
    f"{args.api_url}/api/players/{player_id}/matches/{match_id}", timeout=10
) as response:
    detail = json.load(response)
assert detail["id"] == match_id
with urlopen(f"{args.web_url}/matches/{player_id}/{match_id}", timeout=10) as response:
    assert "O tabuleiro final." in response.read().decode("utf-8")
print(
    "PASS demo sync, persisted dashboard, deterministic metrics and match detail routes"
)

# Read-only diagnostic state; smoke checks never trigger Gemini inference.
with urlopen(
    f"{args.api_url}/api/players/{player_id}/diagnosis?limit=20", timeout=10
) as response:
    diagnosis = json.load(response)
assert "enabled" in diagnosis["capability"]
if diagnosis["report"] is not None:
    assert diagnosis["report"]["source"] == "demo"
    assert diagnosis["report"]["execution"]["status"] == "success"
    assert diagnosis["report"]["evidence"]
print("PASS diagnostic capability/state endpoint (no model request made)")

with urlopen(
    f"{args.api_url}/api/players/{player_id}/conversations", timeout=10
) as response:
    conversations = json.load(response)
assert isinstance(conversations, list)
if conversations:
    with urlopen(
        f"{args.api_url}/api/players/{player_id}/conversations/{conversations[0]['id']}",
        timeout=10,
    ) as response:
        conversation = json.load(response)
    assert conversation["conversation"]["player_id"] == player_id
    assert isinstance(conversation["turns"], list)
print("PASS saved conversation list/detail (no model request made)")

with urlopen(f"{args.api_url}/api/knowledge", timeout=10) as response:
    knowledge = json.load(response)
assert len(knowledge["documents"]) == 5
assert "indexed_chunks" in knowledge
print("PASS curated knowledge catalog/index status (no embedding request made)")

print(
    "HTTP smoke checks passed. Interactive, visual and responsive browser QA is separate."
)
