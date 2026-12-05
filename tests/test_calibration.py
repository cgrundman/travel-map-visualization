import pytest

from main import parse_args
from plotting.calibration import candidates


def test_candidates_do_not_mutate_metadata():
    original = {"Labels": {"Grid": {"Cell Height": 6, "Cell Width": 3}}}
    options = list(candidates(original))
    assert len(options) == 7
    assert options[0][0] == "baseline"
    assert options[1][1]["Labels"]["Grid"]["Cell Height"] == 4
    assert original["Labels"]["Grid"] == {"Cell Height": 6, "Cell Width": 3}


def test_calibration_arguments():
    args = parse_args(["-m", "de", "--year", "2025", "--calibrate-labels"])
    assert args.calibrate_labels and args.year == 2025


@pytest.mark.parametrize("argv", [[], ["--year", "2025", "-o", "mp4"],
                                   ["--year", "2025", "--stats"],
                                   ["--year", "2025", "--labels", "none"]])
def test_invalid_calibration_arguments(argv):
    with pytest.raises(SystemExit):
        parse_args(["--calibrate-labels", *argv])


def test_expansion_candidates_leave_main_map_unchanged():
    metadata = {"Labels": {"Grid": {"Cell Height": 6}}, "Expansions": [{}]}
    options = list(candidates(metadata, expansion_index=0))
    assert options[1][1]["Labels"] == metadata["Labels"]
    assert options[1][1]["Expansions"][0]["Labels"]["Grid"]["Cell Height"] == 4
    assert metadata["Expansions"] == [{}]
    args = parse_args(["-m", "eu", "--year", "2026", "--calibrate-labels", "--calibrate-expansion", "0"])
    assert args.calibrate_expansion == 0


def test_calibration_writes_comparison_and_uses_preview(tmp_path, monkeypatch):
    import csv
    from unittest.mock import Mock

    import pandas as pd

    from plotting import calibration
    meta = {"Labels": {"Grid": {"Cell Height": 6, "Cell Width": 3}}, "Expansions": [{}]}
    monkeypatch.setattr(calibration.MetaLoader, "load", lambda self: meta)
    monkeypatch.setattr(calibration, "annual_destinations", lambda points, year: points)
    fake = Mock(return_value={"placed": 2, "moved": 1, "unresolved": [],
                               "conflicting_labels": 0, "overlap_pairs": 0, "obstacle_conflicts": 0,
                               "leader_lines": 0, "mean_displacement_pt": 2.0,
                               "max_displacement_pt": 4.0, "axes": [{"axis": 1, "expansion": 0}]})
    monkeypatch.setattr(calibration, "render_single_map", fake)
    args = parse_args(["-m", "eu", "--year", "2026", "--calibrate-labels", "--calibrate-expansion", "0", "--output-dir", str(tmp_path)])
    calibration.calibrate_labels(pd.DataFrame({"date": [pd.Timestamp("2026-01-01")]}), args)
    path = tmp_path / "eu_2026" / "expansion_0" / "comparison.csv"
    with path.open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 7 and rows[0]["candidate"] == "baseline"
    assert "uncapped_dpi" in rows[0] and "axis_metrics" in rows[0]
    assert all(call.args[1].preview and call.args[1].scale == 1 for call in fake.call_args_list)
    assert meta["Expansions"] == [{}]
