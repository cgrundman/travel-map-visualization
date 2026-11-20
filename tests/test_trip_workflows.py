import datetime
import json
from unittest.mock import Mock

import pandas as pd
import pytest

import main as cli
from analysis.trip_reports import trip_destinations
from utils.output_paths import build_output_path


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "trips.json"
    path.write_text(json.dumps({
        "later": {
            "title": "Later", "map": "eu",
            "start": "2026-11-22", "end": "2026-11-23",
            "scale": 3,
        },
        "weekend": {
            "title": "Weekend", "map": "de",
            "start": "2026-11-21", "end": "2026-11-22",
            "scale": 2, "color_mode": "full",
        },
        "earlier": {
            "title": "Earlier", "map": "de",
            "start": "2026-10-10", "end": "2026-10-10",
        },
    }), encoding="utf-8")
    return path


@pytest.fixture
def points():
    return pd.DataFrame({
        "submap": ["NI", "NI", "NI", "ST", "ST", "HE", "HE", "SH"],
        "name": ["A", "A", "B", "C", "C", "D", "E", "F"],
        "latitude": [1, 1, 2, 3, 3, 4, 5, 6],
        "longitude": [1, 1, 2, 3, 3, 4, 5, 6],
        "date": pd.to_datetime([
            "2026-11-20", "2026-11-21", "2026-11-21",
            "2026-11-22", "2026-11-22", None, "2026-11-23", "2026-11-21"
        ]),
    })


def run_cli(monkeypatch, args):
    monkeypatch.setattr("sys.argv", ["main.py", *args])
    cli.main()


def test_trip_destinations_inclusive_unique(points):
    result = trip_destinations(points, "2026-11-21", "2026-11-22")
    assert result["name"].tolist() == ["B", "F", "C"]
    assert points["date"].notna().sum() == 7


def test_empty_trip(points):
    result = trip_destinations(points, "2025-01-01", "2025-01-01")
    assert result.empty
    assert list(result.columns) == ["submap", "name", "latitude", "longitude", "date"]


def test_trip_list_no_map_data(monkeypatch, catalog, capsys):
    load = Mock()
    monkeypatch.setattr(cli, "PointsLoader", load)
    run_cli(monkeypatch, ["--list-trips", "--trip-file", str(catalog)])
    output = capsys.readouterr().out
    assert output.index("earlier |") < output.index("weekend |") < output.index("later |")
    load.assert_not_called()


def test_trip_summary_with_csv(monkeypatch, catalog, points, tmp_path, capsys):
    load = Mock()
    load.return_value.load.return_value = points
    monkeypatch.setattr(cli, "PointsLoader", load)
    render = Mock()
    monkeypatch.setattr(cli, "render_maps", render)
    target = tmp_path / "reports" / "weekend.csv"
    run_cli(monkeypatch, [
        "--trip", "weekend", "--summary", "--trip-file", str(catalog),
        "--csv", str(target),
    ])
    output = capsys.readouterr().out
    assert "Calendar days: 2" in output
    assert "New destinations: 3" in output
    assert "Regions with new destinations: 3" in output
    assert "Days with new destinations: 2" in output
    assert pd.read_csv(target)["name"].tolist() == ["B", "F", "C"]
    load.assert_called_once_with("de")
    render.assert_not_called()


def test_trip_batch_reuses_data_and_preserves_presets(monkeypatch, catalog, points, tmp_path):
    load = Mock()
    load.return_value.load.return_value = points
    render = Mock()
    monkeypatch.setattr(cli, "PointsLoader", load)
    monkeypatch.setattr(cli, "render_maps", render)
    run_cli(monkeypatch, ["--all-trips", "--trip-file", str(catalog),
                        "--output-dir", str(tmp_path)])
    requests = [call.args[1] for call in render.call_args_list]
    assert [r.name for r in requests] == ["earlier", "weekend", "later"]
    assert [r.map for r in requests] == ["de", "de", "eu"]
    assert [r.scale for r in requests] == [3, 2, 3]
    assert [r.color_mode for r in requests] == ["binary", "full", "binary"]
    assert requests[1].start_date == datetime.date(2026, 11, 21)
    assert requests[1].end_date == datetime.date(2026, 11, 22)
    assert [build_output_path(r, "png") for r in requests] == [
        tmp_path / name for name in ("earlier.png", "weekend.png", "later.png")
    ]
    assert [call.args for call in load.call_args_list] == [("de",), ("eu",)]


def test_batch_overrides(monkeypatch, catalog, points):
    load = Mock()
    load.return_value.load.return_value = points
    render = Mock()
    monkeypatch.setattr(cli, "PointsLoader", load)
    monkeypatch.setattr(cli, "render_maps", render)
    run_cli(monkeypatch, ["--all-trips", "--trip-file", str(catalog),
                        "-s", "4", "--color-mode", "progressive"])
    assert all(
        call.args[1].scale == 4 and call.args[1].color_mode == "progressive"
        for call in render.call_args_list
    )


@pytest.mark.parametrize("flag", ["--list-trips", "--all-trips"])
def test_empty_catalog(tmp_path, monkeypatch, capsys, flag):
    path = tmp_path / "trips.json"
    path.write_text("{}", encoding="utf-8")
    load = Mock()
    monkeypatch.setattr(cli, "PointsLoader", load)
    run_cli(monkeypatch, [flag, "--trip-file", str(path)])
    assert "No saved trips." in capsys.readouterr().out
    load.assert_not_called()


@pytest.mark.parametrize("extras", [
    ["--list-trips", "--all-trips"],
    ["--list-trips", "-m", "de"],
    ["--list-trips", "--trip", "weekend"],
    ["--all-trips", "--name", "collision"],
    ["--all-trips", "--title", "One title"],
    ["--all-trips", "-m", "de"],
    ["--all-trips", "-o", "mp4"],
    ["--all-trips", "--date", "2026-11-21"],
    ["--all-trips", "--stats"],
    ["--all-trips", "--summary"],
    ["--summary"],
    ["--trip", "weekend", "--summary", "--stats"],
    ["--trip", "weekend", "--summary", "--annual"],
    ["--trip", "weekend", "--summary", "--scale", "2"],
    ["--trip", "weekend", "--summary", "--from", "2026-11-21"],
    ["--trip", "weekend", "--csv", "report.csv"],
])
def test_trip_workflow_conflicts(catalog, extras):
    with pytest.raises(SystemExit):
        cli.parse_args(["--trip-file", str(catalog), *extras])


def test_summary_cannot_overwrite_catalog(catalog):
    with pytest.raises(SystemExit):
        cli.parse_args([
            "--trip", "weekend", "--summary",
            "--trip-file", str(catalog), "--csv", str(catalog),
        ])


def test_empty_trip_summary(monkeypatch, catalog, points, capsys):
    load = Mock()
    load.return_value.load.return_value = points
    monkeypatch.setattr(cli, "PointsLoader", load)
    run_cli(monkeypatch, ["--trip", "earlier", "--summary", "--trip-file", str(catalog)])
    output = capsys.readouterr().out
    assert "New destinations: 0" in output
    assert "No newly visited destinations" in output
