"""Public release archives are allowlisted, bounded and verified before installation."""

import hashlib
import json
from zipfile import ZipFile

import pytest
from test_meta_reference import reference as reference
from test_portfolio import owned_records

from app.modules.demo.archive import digest, install, package, release_url
from app.modules.demo.portfolio_app import load_portfolio
from app.modules.demo.portfolio_export import export_portfolio


def test_public_package_roundtrip_and_cached_inner_manifest_integrity(reference, tmp_path):
    source, player, conversation = owned_records(reference)
    directory = tmp_path / "reviewed"
    export_portfolio(source, directory, player, [conversation], 13)
    archive = tmp_path / "public.zip"
    result = package(directory, archive)
    installed = install(archive, result["sha256"], tmp_path / "installed")
    loaded, database = load_portfolio(installed)
    database.close()
    assert loaded.player.id == "portfolio-player"
    assert install(archive, result["sha256"], tmp_path / "installed") == installed
    assert result["files"] == ["manifest.json", "portfolio.json", "reference.sqlite"]
    # Replacing the cache and its inner manifest cannot bypass the pinned outer archive.
    data = json.loads((installed / "portfolio.json").read_text(encoding="utf-8"))
    data["player"]["game_name"] = "Tampered"
    (installed / "portfolio.json").write_text(json.dumps(data), encoding="utf-8")
    manifest = json.loads((installed / "manifest.json").read_text(encoding="utf-8"))
    manifest["files"]["portfolio.json"] = digest(installed / "portfolio.json")
    (installed / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Cached snapshot differs"):
        install(archive, result["sha256"], tmp_path / "installed")


@pytest.mark.parametrize(
    "extra", ["../private.db", "/absolute.db", "coach_turns.json", "nested/manifest.json"]
)
def test_unsafe_archive_paths_and_extra_private_records_are_never_extracted(tmp_path, extra):
    archive = tmp_path / "unsafe.zip"
    with ZipFile(archive, "w") as output:
        output.writestr("manifest.json", "{}")
        output.writestr("portfolio.json", "{}")
        output.writestr("reference.sqlite", b"not a database")
        output.writestr(extra, "must not be extracted")
    with pytest.raises(ValueError, match="exactly the three"):
        install(archive, digest(archive), tmp_path / "installed")
    assert not (tmp_path / "private.db").exists()


def test_wrong_archive_checksum_is_rejected_before_extraction(tmp_path):
    archive = tmp_path / "not-a-zip"
    archive.write_bytes(b"owned incorrect download")
    with pytest.raises(ValueError, match="checksum"):
        install(archive, hashlib.sha256(b"different bytes").hexdigest(), tmp_path / "installed")
    assert not (tmp_path / "installed").exists()


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/owner/repo/releases/download/v1/public.zip",
        "https://localhost/private.zip",
        "file:///private.db",
        "https://user:secret@github.com/owner/repo/releases/download/v1/public.zip",
        "https://github.com/owner/repo/releases/download/v1/public.zip?token=secret",
        "https://github.com/owner/repo/blob/main/private.db",
    ],
)
def test_download_rejects_credentials_arbitrary_hosts_and_non_release_urls(url):
    with pytest.raises(ValueError):
        release_url(url)


def test_public_release_and_fixed_github_asset_redirect_are_allowed():
    assert release_url("https://github.com/owner/repo/releases/download/v1/public.zip")
    assert release_url(
        "https://release-assets.githubusercontent.com/signed?sig=opaque", redirect=True
    )
    with pytest.raises(ValueError):
        release_url("https://evil.example/redirect.zip", redirect=True)
