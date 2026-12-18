from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd
import pytest
from PIL import Image

from publishing.catalog import PlannedMap, build_plan
from publishing import generate


@pytest.fixture
def points():
    return pd.DataFrame({
        "name": ["old", "new", "future"], "submap": ["DE"] * 3,
        "latitude": [1., 2., 3.], "longitude": [1., 2., 3.],
        "date": pd.to_datetime(["2024-01-01", "2025-01-01", "2026-02-01"]),
    })


def test_future_date_change_only_invalidates_affected_periods(points):
    old = build_plan({"de": points}, {})
    year = next(x for x in old if x.kind == "year" and x.key == "2024")
    future = next(x for x in old if x.kind == "year" and x.key == "2026")
    updated = points.copy()
    updated.loc[2, "date"] = pd.Timestamp("2026-03-01")
    fp = lambda entry, data: generate.entry_fingerprint(entry, data, "code", "map", {})
    assert fp(year, points) == fp(year, updated)
    assert fp(future, points) != fp(future, updated)
    assert fp(year, points) != generate.entry_fingerprint(year, points, "changed", "map", {})


def test_map_hash_ignores_location_csv_but_tracks_style(tmp_path):
    base = tmp_path / "de"
    base.mkdir()
    (base / "locations.csv").write_text("old")
    (base / "meta_data.json").write_text("style")
    before = generate.map_fingerprint(tmp_path, "de")
    (base / "locations.csv").write_text("new")
    assert generate.map_fingerprint(tmp_path, "de") == before
    (base / "meta_data.json").write_text("new style")
    assert generate.map_fingerprint(tmp_path, "de") != before


def test_cache_requires_matching_fingerprint_and_asset_bytes(tmp_path, points):
    entry = next(x for x in build_plan({"de": points}, {}) if x.kind == "year")
    path = tmp_path / entry.path
    cache = {"entries": {}}
    assert generate.entry_status(tmp_path, entry, "fp", cache) == "missing"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"asset")
    assert generate.entry_status(tmp_path, entry, "fp", cache) == "untracked"
    cache["entries"][entry.path.as_posix()] = {"fingerprint": "fp", "sha256": generate.file_digest(path)}
    assert generate.entry_status(tmp_path, entry, "fp", cache) == "current"
    assert generate.entry_status(tmp_path, entry, "changed", cache) == "stale"
    path.write_bytes(b"changed")
    assert generate.entry_status(tmp_path, entry, "fp", cache) == "modified"


def test_failed_render_preserves_previous_asset(tmp_path, points, monkeypatch):
    entry = next(x for x in build_plan({"de": points}, {}) if x.kind == "year")
    path = tmp_path / entry.path
    path.parent.mkdir(parents=True)
    path.write_bytes(b"previous")
    monkeypatch.setattr(generate, "render_single_map", Mock(side_effect=RuntimeError("failed")))
    with pytest.raises(RuntimeError):
        generate.render_asset(entry, points, tmp_path, Path("trips.json"), Mock())
    assert path.read_bytes() == b"previous"


def test_valid_render_is_installed_atomically(tmp_path, points, monkeypatch):
    entry = next(x for x in build_plan({"de": points}, {}) if x.kind == "year")
    def render(_points, args, assets=None):
        target = args.output_dir / entry.path
        target.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (20, 10), "navy").save(target, "WEBP")
    monkeypatch.setattr(generate, "render_single_map", render)
    checksum = generate.render_asset(entry, points, tmp_path, Path("trips.json"), Mock())
    assert checksum == generate.file_digest(tmp_path / entry.path)
    assert not list(tmp_path.glob(".render-*"))
