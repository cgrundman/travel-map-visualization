import json
from zipfile import ZipFile

import pytest

from publishing.release import package_site, require_current
from publishing.site import prepare_site
from publishing.verify_release import sha256, verify_release
from publishing.version import read_version

COMMIT = "a" * 40


@pytest.fixture
def package(tmp_path):
    root = tmp_path / "assets"
    asset = root / "eu/overview.webp"
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"fixture asset")
    catalog = {"schema_version": 1, "maps": [{"id": "eu", "entries": [
        {"kind": "overview", "asset": {"path": "eu/overview.webp", "bytes": asset.stat().st_size}}
    ]}]}
    site = tmp_path / "site"
    prepare_site(root, site, catalog=catalog)
    return package_site(site, tmp_path / "dist", read_version(), COMMIT, "static"), site


def test_package_roundtrip_and_immutable(package, tmp_path):
    archive, site = package
    output = tmp_path / "extracted"
    manifest = verify_release(archive, read_version(), COMMIT, output)
    assert manifest["asset_count"] == 1
    assert (output / "eu/overview.webp").read_bytes() == b"fixture asset"
    assert not (output / ".atlas-build").exists()
    assert json.loads((output / "catalog.json").read_text())["atlas_version"] == read_version()
    with pytest.raises(ValueError, match="overwrite"):
        package_site(site, archive.parent, read_version(), COMMIT, "static")
    with pytest.raises(ValueError, match="already exists"):
        verify_release(archive, extract=output)


def test_wrong_commit_and_checksum(package):
    archive, _ = package
    with pytest.raises(ValueError, match="commit mismatch"):
        verify_release(archive, commit="b" * 40)
    with archive.open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_release(archive)


def test_reject_unsafe_member(package):
    archive, _ = package
    with ZipFile(archive, "a") as file:
        file.writestr("../outside", b"unsafe")
    archive.with_suffix(".sha256").write_text(f"{sha256(archive)}  {archive.name}\n")
    with pytest.raises(ValueError, match="Unsafe archive path"):
        verify_release(archive)


def test_preflight_missing_asset(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from pathlib import Path
    monkeypatch.setattr("publishing.release.renderer_fingerprint", lambda root: "renderer")
    monkeypatch.setattr("publishing.release.map_fingerprint", lambda root, code: "map")
    monkeypatch.setattr("publishing.release.entry_fingerprint", lambda *args: "fingerprint")
    entry = SimpleNamespace(map="eu", path=Path("eu/overview.webp"))
    with pytest.raises(ValueError, match="1 required assets are not current"):
        require_current(tmp_path, [entry], {"eu": None}, {})
