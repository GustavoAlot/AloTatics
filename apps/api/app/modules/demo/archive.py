"""Bounded public snapshot packaging/installation. Used explicitly at build time only."""

import hashlib
import re
import shutil
import stat
import tempfile
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from app.modules.demo.portfolio_app import load_portfolio

FILES = frozenset({"portfolio.json", "reference.sqlite", "manifest.json"})
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_FILE_BYTES = {
    "portfolio.json": 5 * 1024 * 1024,
    "manifest.json": 65536,
    "reference.sqlite": 400 * 1024 * 1024,
}
DOWNLOAD_HOSTS = frozenset(
    {
        "github.com",
        "release-assets.githubusercontent.com",
        "objects.githubusercontent.com",
        "github-releases.githubusercontent.com",
    }
)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_sha(value: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("Configure the reviewed archive's lowercase SHA-256")
    return value


def package(directory: Path, output: Path) -> dict[str, object]:
    _, database = load_portfolio(directory)
    database.close()
    if output.exists():
        raise ValueError("Choose a new archive; existing files are never overwritten")
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(FILES):
            path = directory / name
            if path.is_symlink() or path.stat().st_size > MAX_FILE_BYTES[name]:
                raise ValueError("Public artifact exceeds its reviewed file limits")
            info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o444) << 16
            with path.open("rb") as source, archive.open(info, "w") as destination:
                shutil.copyfileobj(source, destination, length=1024 * 1024)
    if output.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("Public archive exceeds the bounded download limit")
    return {"sha256": digest(output), "bytes": output.stat().st_size, "files": sorted(FILES)}


def release_url(url: str, *, redirect: bool = False) -> str:
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in DOWNLOAD_HOSTS
        or parsed.username
        or parsed.password
        or parsed.fragment
        or parsed.port not in {None, 443}
    ):
        raise ValueError("Only credential-free HTTPS GitHub release URLs are accepted")
    if not redirect and (
        parsed.hostname != "github.com"
        or parsed.query
        or not re.fullmatch(
            r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/releases/download/[^/]+/[^/]+\.zip", parsed.path
        )
    ):
        raise ValueError("Configure a fixed public GitHub release asset URL")
    return url


class ReleaseRedirects(HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        release_url(newurl, redirect=True)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url: str, sha: str, output: Path) -> None:
    release_url(url)
    checked_sha(sha)
    deadline = monotonic() + 180
    opener = build_opener(ProxyHandler({}), ReleaseRedirects())
    count = 0
    with opener.open(url, timeout=20) as response, output.open("xb") as destination:
        while block := response.read(1024 * 1024):
            count += len(block)
            if count > MAX_ARCHIVE_BYTES or monotonic() > deadline:
                raise ValueError("Public artifact download exceeded its size/time budget")
            destination.write(block)
    if digest(output) != sha:
        raise ValueError("Downloaded public archive does not match its reviewed SHA-256")


def install(archive_path: Path, sha: str, base: Path) -> Path:
    checked_sha(sha)
    if archive_path.stat().st_size > MAX_ARCHIVE_BYTES or digest(archive_path) != sha:
        raise ValueError("Public archive checksum/size mismatch")
    base.mkdir(parents=True, exist_ok=True)
    target = base / sha
    with tempfile.TemporaryDirectory(prefix="portfolio-stage-", dir=base) as scratch:
        staged = Path(scratch) / "validated"
        staged.mkdir()
        with ZipFile(archive_path) as archive:
            entries = archive.infolist()
            if len(entries) != 3 or {entry.filename for entry in entries} != FILES:
                raise ValueError("Archive must contain exactly the three public files")
            if target.exists():
                info = archive.getinfo("manifest.json")
                if info.file_size > MAX_FILE_BYTES["manifest.json"] or (
                    target / "manifest.json"
                ).read_bytes() != archive.read(info):
                    raise ValueError("Cached snapshot differs from the pinned public archive")
                _, database = load_portfolio(target)
                database.close()
                return target
            for entry in entries:
                if (
                    entry.is_dir()
                    or entry.flag_bits & 1
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.file_size > MAX_FILE_BYTES[entry.filename]
                ):
                    raise ValueError("Unsafe or oversized public archive member")
                count = 0
                with (
                    archive.open(entry) as source,
                    (staged / entry.filename).open("xb") as destination,
                ):
                    while block := source.read(1024 * 1024):
                        count += len(block)
                        if count > MAX_FILE_BYTES[entry.filename]:
                            raise ValueError("Expanded public file exceeds its size budget")
                        destination.write(block)
        _, database = load_portfolio(staged)
        database.close()
        staged.rename(target)
    return target
