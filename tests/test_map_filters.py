import pandas as pd
import pytest

from analysis.map_filters import annual_destinations, date_range_destinations


@pytest.fixture
def points():
    return pd.DataFrame({
        "submap": ["DE", "DE", "DE", "DE"],
        "name": [
            "Berlin",
            "Berlin",
            "Goslar",
            "Munich",
        ],
        "latitude": [52, 52, 51, 48],
        "longitude": [13, 13, 10, 11],
        "date": pd.to_datetime([
            "2024-01-01",
            "2026-01-01",
            "2026-04-15",
            None,
        ]),
    })


def test_annual_destinations(points):
    result = annual_destinations(points, 2026)

    assert len(result) == len(points)
    assert result["date"].notna().sum() == 1

    assert result.loc[2, "date"] == pd.Timestamp(
        "2026-04-15"
    )


def test_repeat_visits_excluded(points):
    result = annual_destinations(points, 2026)

    berlin = result[result["name"] == "Berlin"]

    assert berlin["date"].isna().all()


def test_original_unchanged(points):
    original = points.copy()

    annual_destinations(points, 2026)

    pd.testing.assert_frame_equal(
        points,
        original,
    )


def test_year_without_visits(points):
    result = annual_destinations(points, 2020)

    assert result["date"].isna().all()


def test_trip_inclusive_dates(points):
    result = date_range_destinations(points, "2024-01-01", "2026-04-15")
    assert result.loc[0, "date"] == pd.Timestamp("2024-01-01")
    assert result.loc[2, "date"] == pd.Timestamp("2026-04-15")
    assert pd.isna(result.loc[3, "date"])


def test_trip_excludes_repeat_visits(points):
    original = points.copy()
    result = date_range_destinations(points, "2026-01-01", "2026-01-01")
    assert result["date"].isna().all()
    pd.testing.assert_frame_equal(points, original)


def test_trip_single_day(points):
    result = date_range_destinations(points, "2026-04-15", "2026-04-15")
    assert result["date"].notna().sum() == 1


def test_trip_invalid_range(points):
    with pytest.raises(ValueError):
        date_range_destinations(points, "2026-04-16", "2026-04-15")


def test_annual_history_distinguishes_earlier_visits(points):
    result = annual_destinations(points, 2026)
    assert result["previously_visited"].tolist() == [True, True, False, False]
    future = annual_destinations(points, 2023)
    assert not future["previously_visited"].any()
