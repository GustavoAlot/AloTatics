"""Create a new reviewable public snapshot from explicitly selected local records."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))

from app.core.config import Settings
from app.infrastructure.database import Database
from app.modules.demo.portfolio_export import export_portfolio


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--player", required=True)
    parser.add_argument("--conversation", action="append", required=True)
    parser.add_argument("--set", dest="set_number", type=int, required=True)
    args = parser.parse_args()
    source = Database(Settings().resolved_database_url, read_only=True)
    try:
        manifest = export_portfolio(
            source, args.output, args.player, args.conversation, args.set_number
        )
        print(json.dumps(manifest, ensure_ascii=True, sort_keys=True))
    finally:
        source.close()


if __name__ == "__main__":
    main()
