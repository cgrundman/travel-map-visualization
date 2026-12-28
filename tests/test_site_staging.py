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
    catalog = json.loads((output / "catalog.json").read_text())
    from publishing.version import read_version
    assert catalog["atlas_version"] == read_version()
    assert len(catalog["maps"][0]["entries"]) == 1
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


def test_staging_omits_old_iran_history_even_when_catalog_contains_it(assets, tmp_path):
    catalog = json.loads((assets / "catalog.json").read_text())
    overview = assets / "ir/overview.webp"
    overview.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (10, 10), "navy").save(overview, "WEBP")
    catalog["maps"].append({"id": "ir", "name": "Iran", "entries": [
        {"kind": "overview", "title": "Travel history", "start": "2021-09-01", "end": "2021-10-01",
         "new_destinations": 127, "asset": {"path": "ir/overview.webp", "bytes": overview.stat().st_size}},
        {"kind": "year", "asset": {"path": "ir/calendar/year/2021.webp", "bytes": 20}},
        {"kind": "animation", "asset": {"path": "ir/animation/history.mp4", "bytes": 20}},
    ]})
    (assets / "catalog.json").write_text(json.dumps(catalog))
    output = tmp_path / "site"
    prepare_site(assets, output)
    region = json.loads((output / "catalog.json").read_text())["maps"][1]
    assert region["mode"] == "aspirational"
    assert [entry["kind"] for entry in region["entries"]] == ["overview"]
    assert (region["entries"][0]["title"], region["entries"][0]["new_destinations"], region["entries"][0]["start"]) == ("Aspirational destinations", 0, None)
    assert (output / "ir/overview.webp").is_file()
    assert not (output / "ir/calendar").exists()
    assert not (output / "ir/animation").exists()


def test_staging_excludes_legacy_month_review(assets, tmp_path):
    catalog = json.loads((assets / "catalog.json").read_text())
    root = assets / "eu/history/month"
    root.mkdir(parents=True)
    path = root / "2026-12.webp"
    Image.new("RGB", (10, 10), "navy").save(path, "WEBP")
    catalog["maps"][0]["entries"].extend([
        {"kind": "month", "key": "2026-11",
         "asset": {"path": "eu/calendar/month/2026-11.webp", "bytes": 20}},
        {"kind": "month", "key": "2026-12", "mode": "cumulative",
         "asset": {"path": "eu/history/month/2026-12.webp", "bytes": path.stat().st_size}},
    ])
    stage = tmp_path / "site"
    prepare_site(assets, stage, catalog=catalog)
    entries = json.loads((stage / "catalog.json").read_text())["maps"][0]["entries"]
    assert [entry["kind"] for entry in entries] == ["year", "month"]
    assert entries[-1]["mode"] == "cumulative"
    assert (stage / "eu/history/month/2026-12.webp").exists()
    assert not (stage / "eu/calendar/month/2026-11.webp").exists()
