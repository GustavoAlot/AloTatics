"""Render build: install locked dependencies and verify an immutable public release asset."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/api"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-install", action="store_true", help="Local installed-dependency check"
    )
    parser.add_argument(
        "--archive", type=Path, help="Local reviewed archive; no network download"
    )
    parser.add_argument(
        "--sha256", default=os.environ.get("PORTFOLIO_ARCHIVE_SHA256", "")
    )
    args = parser.parse_args()
    if not args.skip_install:
        for arguments in (
            ["-r", "apps/api/requirements.lock"],
            ["--no-deps", "-e", "./apps/api"],
        ):
            subprocess.run(
                [sys.executable, "-m", "pip", "install", *arguments],
                cwd=ROOT,
                check=True,
            )
    from app.modules.demo.archive import checked_sha, download, install

    sha = checked_sha(args.sha256)
    base = ROOT / ".artifacts/portfolio/releases"
    if args.archive:
        installed = install(args.archive, sha, base)
    else:
        with tempfile.TemporaryDirectory(prefix="portfolio-download-") as scratch:
            archive = Path(scratch) / "portfolio.zip"
            download(os.environ.get("PORTFOLIO_ARCHIVE_URL", ""), sha, archive)
            installed = install(archive, sha, base)
    print(
        f"Verified public snapshot installed at {installed.relative_to(ROOT).as_posix()}"
    )


if __name__ == "__main__":
    main()
