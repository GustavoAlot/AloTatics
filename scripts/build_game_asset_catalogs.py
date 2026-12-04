"""Explicit official Data Dragon metadata snapshots; default check is offline and key-free."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from urllib.request import ProxyHandler, build_opener

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "apps/web/src/features/game-assets/catalogs"
CDN = "https://ddragon.leagueoflegends.com"
LOCALE = "pt_BR"
# Reviewed releases, not a guessed latest-to-set mapping. Unknown scopes fall back to text.
TARGETS = (
    (13, "14.23.1"),
    (13, "14.24.1"),
    (15, "15.16.1"),
    (15, "15.17.1"),
    (16, "15.24.1"),
    (18, "16.22.1"),
    (19, "16.23.1"),
)
Kind = Literal["champion", "trait", "item"]
KINDS: tuple[Kind, ...] = ("champion", "trait", "item")


class SourceImage(BaseModel):
    full: str = ""
    icon: str = ""
    group: str


class SourceEntry(BaseModel):
    id: str
    name: str = Field(max_length=200)
    image: SourceImage


class SourceCatalog(BaseModel):
    version: str
    data: dict[str, SourceEntry]


class AssetEntry(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    file: str | None


class CatalogSource(BaseModel):
    url: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class AssetCatalog(BaseModel):
    set: int = Field(ge=1)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    locale: Literal["pt_BR"] = LOCALE
    captured_at: datetime
    sources: list[CatalogSource] = Field(min_length=3, max_length=3)
    champion: dict[str, AssetEntry]
    trait: dict[str, AssetEntry]
    item: dict[str, AssetEntry]


def safe_file(value: str) -> str | None:
    if not value:
        return None
    if ".." in value or not re.fullmatch(
        r"[\w.-]+\.(?:png|jpg|jpeg|webp)", value, re.ASCII | re.IGNORECASE
    ):
        raise ValueError("Unsafe or unsupported image filename")
    return value


def entry_set(key: str, identifier: str) -> int | None:
    # An explicit asset path is stronger than an identifier's historical naming convention.
    match = re.search(r"(?:TFTSet|Sets/Set)(\d+)(?:/|$)", key)
    if match is None:
        match = re.match(r"(?:TFT(?:Set)?|DA_)(\d+)_", identifier)
    if match is None and identifier.startswith("DA_"):
        match = re.search(r"(\d+)(?:_|$)", identifier)
    return int(match.group(1)) if match else None


def normalize_catalog(
    source: SourceCatalog, kind: Kind, set_number: int
) -> dict[str, AssetEntry]:
    result: dict[str, AssetEntry] = {}
    priorities: dict[str, int] = {}
    ambiguous: set[str] = set()
    for key, entry in source.data.items():
        if not entry.name.strip():
            continue  # Official exports also contain nameless internal placeholders.
        explicit_path = re.search(r"TFTSet(\d+)/", key)
        owner = entry_set(key, entry.id)
        if kind != "item" and owner != set_number:
            continue
        # Generic items can predate their current set. Only explicit set paths constrain them.
        if (
            kind == "item"
            and explicit_path
            and int(explicit_path.group(1)) != set_number
        ):
            continue
        if entry.image.group != f"tft-{kind}":
            raise ValueError("Unexpected image group")
        filename = (
            entry.image.icon
            if kind == "champion" and entry.image.icon
            else entry.image.full
        )
        asset = AssetEntry(name=entry.name, file=safe_file(filename))
        priority = 2 if explicit_path else 1
        if (
            entry.id in result
            and priorities[entry.id] == priority
            and result[entry.id] != asset
        ):
            ambiguous.add(entry.id)
        if entry.id not in result or priority > priorities[entry.id]:
            result[entry.id], priorities[entry.id] = asset, priority
            ambiguous.discard(entry.id)
    for identifier in ambiguous:
        result.pop(identifier, None)  # Never pick an arbitrary colliding mapping.
    return dict(sorted(result.items()))


def source_url(version: str, kind: Kind) -> str:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Invalid version")
    return f"{CDN}/cdn/{version}/data/{LOCALE}/tft-{kind}.json"


def build_catalog(
    set_number: int, version: str, cache_dir: Path | None
) -> AssetCatalog:
    parts = {}
    sources = []
    opener = build_opener(ProxyHandler({}))
    for kind in KINDS:
        url = source_url(version, kind)
        if cache_dir is not None:
            payload = json.loads(
                (cache_dir / f"{version}-{LOCALE}-tft-{kind}.json").read_text(
                    encoding="utf-8"
                )
            )
        else:
            with opener.open(url, timeout=15) as response:
                body = response.read(4_000_001)
                if len(body) > 4_000_000:
                    raise ValueError("Catalog exceeds the bounded response size")
                payload = json.loads(body)
        parsed = SourceCatalog.model_validate(payload)
        canonical = json.dumps(
            payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        sources.append(
            CatalogSource(
                url=url, sha256=hashlib.sha256(canonical.encode()).hexdigest()
            )
        )
        parts[kind] = normalize_catalog(parsed, kind, set_number)
    if not parts["champion"] or not parts["trait"]:
        raise ValueError("Release does not contain the requested set")
    return AssetCatalog(
        set=set_number,
        version=version,
        captured_at=datetime.now(UTC),
        sources=sources,
        **parts,
    )


def check_catalogs() -> list[AssetCatalog]:
    catalogs = []
    for set_number, version in TARGETS:
        catalog = AssetCatalog.model_validate_json(
            (OUTPUT / f"{set_number}-{version}.json").read_text(encoding="utf-8")
        )
        if (catalog.set, catalog.version) != (set_number, version):
            raise ValueError("Unexpected catalog scope")
        if [s.url for s in catalog.sources] != [
            source_url(version, kind) for kind in KINDS
        ]:
            raise ValueError("Unexpected source provenance")
        for kind in KINDS:
            for entry in getattr(catalog, kind).values():
                if entry.file is not None:
                    safe_file(entry.file)
        catalogs.append(catalog)
    return catalogs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Explicitly fetch/rebuild reviewed sources",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        help="Use previously captured official JSON instead of network",
    )
    args = parser.parse_args()
    if args.cache_dir is not None and not args.refresh:
        parser.error("--cache-dir requires --refresh")
    if args.refresh:
        # Prepare every catalog before replacing any committed metadata.
        prepared = [build_catalog(s, v, args.cache_dir) for s, v in TARGETS]
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for catalog in prepared:
            destination = OUTPUT / f"{catalog.set}-{catalog.version}.json"
            temporary = destination.with_suffix(".json.tmp")
            temporary.write_text(
                catalog.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
            temporary.replace(destination)
    catalogs = check_catalogs()
    print(
        json.dumps(
            {
                "status": "ok",
                "catalogs": len(catalogs),
                "sets": sorted({c.set for c in catalogs}),
            }
        )
    )


if __name__ == "__main__":
    main()
