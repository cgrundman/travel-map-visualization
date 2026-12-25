import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from data.trips_loader import Trip
from publishing.catalog import build_catalog, build_plan, write_catalog


@pytest.fixture
def plan():
    points = pd.DataFrame({
        "name": ["A", "A", "B", "C", "D"],
        "submap": ["DE"] * 5, "latitude": [1., 1., 2., 3., 4.],
        "longitude": [1., 1., 2., 3., 4.],
        "date": pd.to_datetime(["2024-02-29", "2026-01-01", "2026-02-01", "2026-02-01", None]),
    })
    trips = {"weekend": Trip("weekend", "Weekend", "de", date(2026, 2, 1), date(2026, 2, 2))}
    return build_plan({"de": points}, trips)


def test_plan_has_unique_first_visit_periods_and_trip(plan):
    counts = {(item.kind, item.key): item.new_destinations for item in plan}
    assert counts["month", "2024-02"] == 1
    assert counts["year", "2024"] == 1
    assert all(kind != "day" for kind, _ in counts)
    assert ("month", "2026-01") not in counts
    assert counts["month", "2026-02"] == counts["year", "2026"] == 2
    assert counts["trip", "weekend"] == 2
    assert counts["animation", "history"] == 3
    assert len({item.path for item in plan}) == len(plan)
    assert all("--web" in item.render_args for item in plan)


def save_test_asset(tmp_path, entry):
    path = tmp_path / entry.path
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (240, 120), "navy").save(path, format="WEBP", lossless=True)
    return path


def test_catalog_only_lists_existing_validated_assets(plan, tmp_path):
    entry = next(item for item in plan if item.kind == "month" and item.key == "2026-02")
    path = save_test_asset(tmp_path, entry)
    result = build_catalog(plan, tmp_path, ["de"])
    assert result["schema_version"] == 1
    entries = result["maps"][0]["entries"]
    assert len(entries) == 1
    assert entries[0]["id"] == "de:month:2026-02"
    assert entries[0]["start"] == "2026-02-01"
    assert entries[0]["end"] == "2026-02-28"
    assert entries[0]["asset"] == {"path": entry.path.as_posix(), "format": "webp",
                                   "width": 240, "height": 120, "bytes": path.stat().st_size}
    target = tmp_path / "catalog.json"
    write_catalog(result, target)
    assert json.loads(target.read_text()) == result


def test_empty_catalog_is_valid(plan, tmp_path):
    result = build_catalog(plan, tmp_path, ["de", "eu"])
    assert all(not item["entries"] for item in result["maps"])


def test_corrupt_asset_prevents_publication(plan, tmp_path):
    entry = next(item for item in plan if item.kind == "year")
    path = tmp_path / entry.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not an image")
    with pytest.raises(OSError):
        build_catalog(plan, tmp_path, ["de"])


def test_animation_metadata(monkeypatch, plan, tmp_path):
    from unittest.mock import Mock
    from publishing import catalog

    entry = next(item for item in plan if item.kind == "animation")
    path = tmp_path / entry.path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"test video")
    fake = Mock(return_value=Mock(stdout=json.dumps({
        "streams": [{"width": 640, "height": 480}],
        "format": {"format_name": "mov,mp4", "duration": "3.5"},
    })))
    monkeypatch.setattr(catalog.subprocess, "run", fake)
    result = build_catalog(plan, tmp_path, ["de"])
    asset = result["maps"][0]["entries"][0]["asset"]
    assert (asset["format"], asset["width"], asset["duration_seconds"]) == ("mp4", 640, 3.5)
    assert fake.call_args.args[0][0] == "ffprobe"


def test_existing_daily_map_is_not_published(plan, tmp_path):
    path = tmp_path / "de/calendar/day/2026-02-01.webp"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (240, 120), "navy").save(path, format="WEBP")
    result = build_catalog(plan, tmp_path, ["de"])
    assert result["maps"][0]["entries"] == []
    assert not any("--day" in item.render_args for item in plan)


def test_aspirational_iran_plans_only_progressive_overview(tmp_path):
    points = pd.DataFrame({"name": ["A", "B"], "submap": ["00", "01"],
                           "latitude": [30., 31.], "longitude": [50., 51.],
                           "date": pd.to_datetime(["2021-09-01", None])})
    trips = {"synthetic": Trip("synthetic", "Simulation", "ir", date(2021, 9, 1), date(2021, 9, 2))}
    plan = build_plan({"ir": points}, trips)
    assert len(plan) == 1
    entry = plan[0]
    assert (entry.kind, entry.key, entry.path.as_posix()) == ("overview", "overview", "ir/overview.webp")
    assert (entry.start, entry.end, entry.new_destinations) == (None, None, 0)
    assert entry.render_args == ("-m", "ir", "--web", "--color-mode", "progressive")
    save_test_asset(tmp_path, entry)
    catalog = build_catalog(plan, tmp_path, ["ir"])
    region = catalog["maps"][0]
    assert region["mode"] == "aspirational"
    assert region["entries"][0]["start"] is None
    assert region["entries"][0]["new_destinations"] == 0
