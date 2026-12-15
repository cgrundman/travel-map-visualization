from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from analysis.map_filters import date_range_destinations
from analysis.periods import selected_period
from main import parse_args
from utils.output_paths import build_output_path


@pytest.mark.parametrize("argv, kind, start, end, filename", [
    (["--day", "2024-02-29"], "day", date(2024, 2, 29), date(2024, 2, 29), "eu_3_day_2024-02-29.png"),
    (["--month", "2024-02"], "month", date(2024, 2, 1), date(2024, 2, 29), "eu_3_month_2024-02.png"),
    (["--month", "2025-12"], "month", date(2025, 12, 1), date(2025, 12, 31), "eu_3_month_2025-12.png"),
    (["--year", "2026"], "year", date(2026, 1, 1), date(2026, 12, 31), "eu_3_annual_2026.png"),
])
def test_period_selection(argv, kind, start, end, filename):
    args = parse_args(argv)
    period = selected_period(args)
    assert (period.kind, period.start, period.end) == (kind, start, end)
    assert build_output_path(args, "png") == Path("plots") / filename


@pytest.mark.parametrize("argv", [
    ["--month", "2026-13"], ["--month", "2026-1"], ["--month", "2026-01-01"],
    ["--day", "2025-02-29"], ["--day", "1600-01-01"], ["--month", "2262-01"],
    ["--month", "2026-01", "--date", "2026-01-01"],
    ["--day", "2026-01-01", "--year", "2026"],
    ["--month", "2026-01", "--from", "2026-01-01", "--to", "2026-01-02"],
    ["--day", "2026-01-01", "--stats"],
    ["--month", "2026-01", "-o", "mp4"],
])
def test_invalid_calendar_selection(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_as_of_date_is_not_period():
    assert selected_period(parse_args(["--date", "2026-01-01"])) is None


def test_period_preserves_history_and_never_uses_future_visits():
    points = pd.DataFrame({
        "name": ["old", "new", "future", "unvisited"],
        "submap": ["DE"] * 4, "latitude": [1., 2., 3., 4.], "longitude": [1., 2., 3., 4.],
        "date": pd.to_datetime(["2026-01-01", "2026-02-28", "2026-03-01", None]),
    })
    result = date_range_destinations(points, "2026-02-01", "2026-02-28")
    assert result.previously_visited.tolist() == [True, False, False, False]
    assert result.date.notna().tolist() == [False, True, False, False]
    assert points.date.notna().sum() == 3
