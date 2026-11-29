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
