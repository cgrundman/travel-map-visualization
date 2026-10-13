import pandas as pd
import pytest

from analysis import travel_stats as stats
from plotting.travel_charts import save_chart


@pytest.fixture
def points():
    """Create sample travel data with repeat visits."""

    return pd.DataFrame({
        "submap": ["HE", "HE", "HE", "HE", "SH"],
        "name": ["A", "A", "B", "A", "C"],
        "latitude": [51, 51, 52, 51, 54],
        "longitude": [9, 9, 10, 9, 11],
        "date": pd.to_datetime([
            "2025-01-03",
            "2026-01-05",
            None,
            None,
            "2026-01-06",
        ]),
    })

def test_completion(points):
    """Verify regional completion calculations."""

    result = stats.regional_completion(points)

    assert result.loc["HE"].to_dict() == {
        "total": 2,
        "visited": 1,
        "remaining": 1,
        "percent": 50.0,
    }

    assert result.loc["SH", "percent"] == 100

def test_empty(points):
    """Verify behavior when no destinations exist."""

    empty = points.iloc[:0]

    assert stats.regional_completion(empty).empty

def test_unvisited(points):
    """Verify behavior when no destinations have been visited."""

    points["date"] = pd.NaT

    result = stats.regional_completion(points)

    assert result["visited"].sum() == 0
    assert result["percent"].sum() == 0

def test_remaining(points):
    """Verify that only unvisited destinations are returned."""

    remaining = stats.remaining_destinations(points)

    assert remaining["name"].tolist() == ["B"]

def test_filter_submap(points):
    """Verify valid and invalid submap filtering."""

    selected = stats.filter_submap(points, "HE")

    assert len(selected) == 4
    assert selected["submap"].eq("HE").all()

    with pytest.raises(ValueError):
        stats.filter_submap(points, "XX")

def test_annual(points):
    """Verify that repeat visits do not inflate annual progress."""

    counts = stats.new_destinations(points)

    assert counts.rename(index=str).to_dict() == {
        "2025": 1,
        "2026": 1,
    }

def test_monthly(points):
    """Verify monthly aggregation of first visits."""

    counts = stats.new_destinations(points, "M")

    assert counts.rename(index=str).to_dict() == {
        "2025-01": 1,
        "2026-01": 1,
    }

def test_progress(points):
    """Verify cumulative progress and missing months."""

    report = stats.cumulative_progress(points, "M")

    assert len(report) == 13

    assert report["visited"].tolist() == (
        [1] * 12 + [2]
    )

    assert report["percent"].iloc[-1] == 66.7

def test_csv(points, tmp_path):
    """Verify CSV export and directory creation."""

    target = tmp_path / "reports" / "annual.csv"

    report = stats.new_destinations(
        points
    ).reset_index()

    stats.export_csv(report, target)

    assert target.exists()

    loaded = pd.read_csv(target)

    assert loaded["date"].tolist() == [
        2025,
        2026,
    ]

def test_chart(points, tmp_path):
    """Verify that a PNG chart is generated."""

    target = tmp_path / "chart.png"

    report = stats.cumulative_progress(points)

    save_chart(
        report,
        target,
        "Test",
    )

    assert target.exists()

    assert target.read_bytes().startswith(
        b"\x89PNG"
    )