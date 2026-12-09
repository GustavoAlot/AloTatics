"""Build bounded API metadata from explicitly captured official JSON; no network by default."""

import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))
sys.path.insert(0, str(ROOT))

from app.modules.players.catalog import UnitReference

from scripts.build_game_asset_catalogs import (
    CDN,
    TARGETS,
    SourceCatalog,
    normalize_catalog,
)

OUTPUT = ROOT / "apps/api/app/data/game-reference.json"


class PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def plain(value: str) -> str:
    parser = PlainText()
    parser.feed(value)
    return " ".join("".join(parser.parts).split())


def build() -> dict[str, object]:
    result: dict[str, object] = {}
    provenance = []
    for set_number, version in TARGETS:
        filename = f"{version}-pt_BR-tft-champion.json"
        raw = (ROOT / ".artifacts/ddragon" / filename).read_bytes()
        data = json.loads(raw)
        source = SourceCatalog.model_validate(data)
        if source.version != version:
            raise ValueError("Unexpected official source version")
        names = normalize_catalog(source, "champion", set_number)
        url = f"{CDN}/cdn/{version}/data/pt_BR/tft-champion.json"
        provenance.append({"url": url, "sha256": hashlib.sha256(raw).hexdigest()})
        unlocks = {}
        unlock_url = f"{CDN}/cdn/{version}/data/pt_BR/tft-unlockable.json"
        if set_number == 19:
            unlock_raw = (
                ROOT / ".artifacts/ddragon" / f"{version}-pt_BR-tft-unlockable.json"
            ).read_bytes()
            unlock_data = json.loads(unlock_raw)
            if unlock_data["version"] != version:
                raise ValueError("Unexpected unlock source version")
            unlocks = unlock_data["data"]
            provenance.append(
                {"url": unlock_url, "sha256": hashlib.sha256(unlock_raw).hexdigest()}
            )
        units = {}
        for identifier, name in sorted(names.items()):
            entries = [
                entry for entry in data["data"].values() if entry["id"] == identifier
            ]
            costs = {entry.get("cost") for entry in entries}
            cost = next(iter(costs)) if len(costs) == 1 else None
            if cost is not None and (type(cost) is not int or not 0 <= cost <= 20):
                raise ValueError("Invalid explicit unit cost")
            unlock = unlocks.get(identifier, {})
            reference = UnitReference(
                name=name.name,
                cost=cost,
                required_player_level=unlock.get("requiredPlayerLevel"),
                requires_post_combat_unlock=unlock.get("requiresPostCombatUnlock"),
                field_in_combat=unlock.get("fieldInCombat"),
                unlock_conditions=[
                    plain(condition["description"])
                    for condition in unlock.get("conditions", [])
                ],
                source_urls=[url] + ([unlock_url] if unlock else []),
                source_version=version,
            )
            units[identifier] = reference.model_dump(mode="json")
        result[f"{set_number}:{version.rsplit('.', 1)[0]}"] = units
    result["_provenance"] = provenance
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--check-sources",
        action="store_true",
        help="Also compare with ignored, locally captured official source JSON",
    )
    args = parser.parse_args()
    if args.write:
        expected = build()
        OUTPUT.write_text(
            json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    else:
        stored = json.loads(OUTPUT.read_text(encoding="utf-8"))
        for scope, entries in stored.items():
            if scope == "_provenance":
                for provenance in entries:
                    if not provenance["url"].startswith(
                        CDN + "/cdn/"
                    ) or not re.fullmatch(r"[a-f0-9]{64}", provenance["sha256"]):
                        raise ValueError("Invalid reference provenance")
            else:
                for value in entries.values():
                    UnitReference.model_validate(value)
        if args.check_sources and stored != build():
            raise SystemExit(
                "Reference differs from captured sources; review changes explicitly"
            )
    print("Reviewed official reference snapshot verified")
