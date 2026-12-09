"""Derive backend display identities from the reviewed, source-hashed web catalogs."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "apps/api/app/data/game-identity.json"


def build() -> dict[str, object]:
    result: dict[str, object] = {}
    for path in sorted(
        (ROOT / "apps/web/src/features/game-assets/catalogs").glob("*.json")
    ):
        catalog = json.loads(path.read_text(encoding="utf-8"))
        result[f"{catalog['set']}:{catalog['version']}"] = {
            "sources": catalog["sources"],
            **{
                kind: {key: value["name"] for key, value in catalog[kind].items()}
                for kind in ("champion", "item", "trait")
            },
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    expected = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if args.write:
        OUTPUT.write_text(expected, encoding="utf-8")
    elif not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
        raise SystemExit(
            "Backend identities differ from reviewed catalogs; rebuild explicitly"
        )
