import pandas as pd
import pytest

from data.points_loader import PointsLoader


@pytest.fixture
def sample_locations():
    """Create sample travel locations for validation tests."""

    return pd.DataFrame({
        "name": ["Kassel", "Lübeck"],
        "submap": ["HE", "SH"],
        "latitude": [51.3127, 53.8655],
        "longitude": [9.4797, 10.6866],
        "date": ["20250301", "20210815"],
    })


def test_valid_coordinates(sample_locations):
    PointsLoader.validate_coordinates(sample_locations)


@pytest.mark.parametrize(
    "column, value",
    [
        ("latitude", 91),
        ("latitude", -91),
        ("longitude", 181),
        ("longitude", -181),
        ("latitude", None),
        ("longitude", None),
    ],
)
def test_invalid_coordinates(sample_locations, column, value):
    sample_locations.loc[0, column] = value

    with pytest.raises(ValueError):
        PointsLoader.validate_coordinates(sample_locations)


def test_valid_dates(sample_locations):
    dates = PointsLoader.parse_dates(sample_locations)

    assert dates.iloc[0] == pd.Timestamp("2025-03-01")
    assert dates.iloc[1] == pd.Timestamp("2021-08-15")


@pytest.mark.parametrize(
    "invalid_date",
    [
        "20260230",
        "20261301",
        "20260229",
        "2026011",
        "invalid",
    ],
)
def test_invalid_dates(sample_locations, invalid_date):
    sample_locations.loc[0, "date"] = invalid_date

    with pytest.raises(ValueError):
        PointsLoader.parse_dates(sample_locations)


def test_unvisited_location(sample_locations):
    sample_locations.loc[0, "date"] = ""

    dates = PointsLoader.parse_dates(sample_locations)

    assert pd.isna(dates.iloc[0])


def test_duplicate_locations(sample_locations):
    duplicated = pd.concat(
        [sample_locations, sample_locations],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        PointsLoader.validate_duplicates(duplicated)


def test_load_locations(sample_locations, tmp_path):
    sample_locations.to_csv(
        tmp_path / "locations.csv",
        index=False,
    )

    result = PointsLoader(tmp_path).load()

    assert len(result) == 2
    assert result.crs.to_epsg() == 4326
    assert result.geometry.iloc[0].x == pytest.approx(9.4797)
    assert result.geometry.iloc[0].y == pytest.approx(51.3127)