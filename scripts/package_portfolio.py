"""Package exactly the three reviewed public files, without source/private databases."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))

from app.modules.demo.archive import package


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory", type=Path, default=ROOT / ".artifacts/portfolio/current"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.with_suffix(".zip.sha256").exists():
        raise ValueError(
            "Choose a new checksum file; existing files are never overwritten"
        )
    result = package(args.directory, args.output)
    args.output.with_suffix(".zip.sha256").write_text(
        f"{result['sha256']}  {args.output.name}\n", encoding="ascii"
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
