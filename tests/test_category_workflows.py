from unittest.mock import Mock

import pandas as pd
import pytest

import main as cli
from analysis.travel_stats import category_completion
from analysis.trip_reports import trip_destinations
from data.categories import filter_categories
from plotting.regions import calculate_regional_ratios


@pytest.fixture
def points():
    return pd.DataFrame({
        "submap": ["NI", "NI", "ST", "ST"],
        "name": ["A", "A", "B", "C"],
        "latitude": [51, 51, 52, 53], "longitude": [9, 9, 10, 11],
        "category": ["castle", "castle", "museum", "castle"],
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-02", None]),
    })


def test_category_counts_unique_sites(points):
    result = category_completion(points)
    assert result.loc["castle", "total"] == 2
    assert result.loc["castle", "visited"] == 1
    assert result.loc["museum", "visited"] == 1


def test_trip_categories(points):
    result = trip_destinations(points, "2026-01-01", "2026-01-02")
    assert result["category"].tolist() == ["castle", "museum"]


def test_filter_categories_union(points):
    assert len(filter_categories(points, ["castle", "museum"])) == 4
    assert len(filter_categories(points, ["castle"])) == 3
    assert len(points) == 4


def test_cli_category_filter(points, monkeypatch):
    load = Mock()
    load.return_value.load.return_value = points
    render = Mock()
    monkeypatch.setattr(cli, "PointsLoader", load)
    monkeypatch.setattr(cli, "render_maps", render)
    monkeypatch.setattr("sys.argv", ["main.py", "-m", "de", "--category", "castle"])
    cli.main()
    assert set(render.call_args.args[0]["category"]) == {"castle"}


def test_category_parser():
    assert cli.parse_args(["--category", "CASTLE", "--category", "museum"]).category == [
        "castle", "museum"
    ]
    with pytest.raises(SystemExit):
        cli.parse_args(["--category", "invalid"])
    with pytest.raises(SystemExit):
        cli.parse_args(["--list-trips", "--category", "castle"])


def test_empty_region_category_color(points):
    ratios = calculate_regional_ratios(
        filter_categories(points, ["museum"]),
        [{"Name": "NI"}, {"Name": "ST"}, {"Name": "AUT", "Background": True}],
        pd.Timestamp("2026-01-03"), empty_as_unvisited=True,
    )
    assert ratios == {"NI": 0.0, "ST": 1.0, "AUT": 1.0}
