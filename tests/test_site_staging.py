import json

import pytest
from PIL import Image

from publishing.site import prepare_site


@pytest.fixture
def assets(tmp_path):
    root = tmp_path / "assets"
    path = root / "eu/calendar/year/2026.webp"
    path.parent.mkdir(parents=True)
    Image.new("RGB", (10, 10), "navy").save(path, "WEBP")
    entry = {"kind": "year", "asset": {"path": "eu/calendar/year/2026.webp", "bytes": path.stat().st_size}}
    daily = {"kind": "day", "asset": {"path": "eu/calendar/day/2026-01-01.webp", "bytes": 20}}
    (root / "catalog.json").write_text(json.dumps({"schema_version": 1, "maps": [{"id": "eu", "entries": [entry, daily]}]}))
    return root


def test_stage_only_manifest_assets_and_replace_managed_site(assets, tmp_path):
    output = tmp_path / "site"
    prepare_site(assets, output)
    assert (output / "index.html").is_file()
    assert (output / ".nojekyll").is_file()
    assert (output / "eu/calendar/year/2026.webp").is_file()
    assert not (output / "eu/calendar/day").exists()
    assert len(json.loads((output / "catalog.json").read_text())["maps"][0]["entries"]) == 1
    (output / "stale.txt").write_text("obsolete generated file")
    prepare_site(assets, output)
    assert not (output / "stale.txt").exists()


def test_refuse_unmanaged_or_oversize_output(assets, tmp_path):
    output = tmp_path / "site"
    output.mkdir()
    (output / "user-file.txt").write_text("keep")
    with pytest.raises(ValueError, match="unmanaged"):
        prepare_site(assets, output)
    assert (output / "user-file.txt").exists()
    with pytest.raises(ValueError, match="budget"):
        prepare_site(assets, tmp_path / "other", max_bytes=1)


def test_missing_asset_does_not_replace_site(assets, tmp_path):
    output = tmp_path / "site"
    prepare_site(assets, output)
    (assets / "eu/calendar/year/2026.webp").unlink()
    with pytest.raises(ValueError, match="Missing"):
        prepare_site(assets, output)
    assert (output / "eu/calendar/year/2026.webp").is_file()
