from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest
from PIL import Image

from plotting.regions import calculate_regional_ratios
from plotting.destinations import classify_destinations
from publishing.catalog import build_plan
from publishing.generate import entry_fingerprint, render_asset
from publishing.history import month_snapshot, snapshot_metadata
from utils.output_paths import build_output_path


@pytest.fixture
def points():
    return pd.DataFrame({
        "name": ["A", "A", "B", "C", "D"],
        "submap": ["BE", "BE", "BE", "BE", "FR"],
        "latitude": [1., 1., 2., 3., 4.],
        "longitude": [1., 1., 2., 3., 4.],
        "date": pd.to_datetime(["2025-03-01", "2026-12-10", "2026-12-31", None, "2027-01-01"]),
    })


def test_snapshot_progresses_and_counts_unique_sites(points):
    snapshot = month_snapshot(points, date(2026, 12, 31))
    assert len(snapshot) == 4
    cutoff = pd.Timestamp("2026-12-31")
    masks = classify_destinations(snapshot, cutoff)
    assert snapshot.loc[masks["visited"], "name"].tolist() == ["A", "B"]
    assert snapshot.loc[masks["unvisited"], "name"].tolist() == ["C", "D"]
    assert not masks["active"].any()
    ratios = calculate_regional_ratios(snapshot, [{"Name": "BE"}, {"Name": "FR"}], cutoff)
    assert ratios == {"BE": 2 / 3, "FR": 0.0}
    assert calculate_regional_ratios(month_snapshot(points, date(2025, 3, 31)),
                                     [{"Name": "BE"}], pd.Timestamp("2025-03-31"))["BE"] == 1 / 3


def test_catalog_preserves_annual_reviews_and_counts(points):
    plan = build_plan({"eu": points}, {})
    entry = next(e for e in plan if e.kind == "month" and e.key == "2026-12")
    assert entry.path.as_posix() == "eu/history/month/2026-12.webp"
    assert entry.render_args[-5:] == ("2026-12-31", "--color-mode", "progressive", "--labels", "none")
    assert entry.metadata()["mode"] == "cumulative"
    assert (entry.new_destinations, entry.visited_destinations, entry.total_destinations) == (1, 2, 4)
    annual = next(e for e in plan if e.kind == "year" and e.key == "2026")
    assert annual.path.as_posix() == "eu/calendar/year/2026.webp"
    assert annual.render_args[-2:] == ("--year", "2026")
    assert "mode" not in annual.metadata()


def test_future_date_changes_do_not_invalidate_earlier_snapshot(points):
    entry = next(e for e in build_plan({"eu": points}, {}) if e.kind == "month" and e.key == "2026-12")
    changed = points.copy()
    changed.loc[4, "date"] = pd.Timestamp("2027-02-01")
    fp = lambda p: entry_fingerprint(entry, p, "renderer", "map", {})
    assert fp(points) == fp(changed)
    changed.loc[4, "date"] = pd.Timestamp("2026-02-01")
    assert fp(points) != fp(changed)


def test_snapshot_renders_as_of_and_installs_new_canonical_path(tmp_path, points, monkeypatch):
    from publishing import generate
    entry = next(e for e in build_plan({"eu": points}, {}) if e.kind == "month" and e.key == "2026-12")
    base = {"Text": [{"type": "Subtitle", "text": "old"}], "Colors": {}}
    monkeypatch.setattr(generate, "MetaLoader", lambda code: Mock(load=lambda: base))
    def render(data, request, assets=None, metadata=None):
        assert request.date.isoformat() == "2026-12-31"
        assert request.color_mode == "progressive" and request.labels == "none"
        assert data["date"].notna().sum() == 2
        assert metadata["Text"][0]["text"] == "Through 2026-12"
        path = build_output_path(request, "webp")
        path.parent.mkdir(parents=True)
        Image.new("RGB", (20, 10), "navy").save(path, "WEBP")
    monkeypatch.setattr(generate, "render_single_map", render)
    render_asset(entry, points, tmp_path, Path("trips.json"), Mock())
    assert (tmp_path / entry.path).is_file()
    assert base["Text"][0]["text"] == "old"
    assert not (tmp_path / "eu/calendar/month/2026-12.webp").exists()
