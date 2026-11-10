import datetime

import pytest

from main import parse_args


def test_trip():
    args = parse_args(["--from", "2026-11-21", "--to", "2026-11-22", "--title", "Weekend"])
    assert args.start_date == datetime.date(2026, 11, 21)
    assert args.end_date == datetime.date(2026, 11, 22)
    assert args.title == "Weekend"


@pytest.mark.parametrize("argv", [
    ["--from", "2026-11-21"],
    ["--to", "2026-11-22"],
    ["--from", "2026-11-22", "--to", "2026-11-21"],
    ["--from", "2026-11-21", "--to", "2026-11-22", "--year", "2026"],
    ["--from", "2026-11-21", "--to", "2026-11-22", "-o", "mp4"],
    ["--from", "2026-11-21", "--to", "2026-11-22", "--stats"],
    ["--title", "Weekend"],
])
def test_invalid_trip(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)
