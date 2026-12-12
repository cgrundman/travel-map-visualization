import pandas as pd
import pytest

from plotting.regions import (
    calculate_regional_ratios,
    resolve_color_mode,
)


@pytest.fixture
def points():
    return pd.DataFrame({
        "submap": ["A", "A", "B", "C", "D"],
        "date": pd.to_datetime([
            "2026-01-01",
            None,
            None,
            "2027-01-01",
            "2026-06-15",
        ]),
    })


@pytest.fixture
def submaps():
    return [
        {"Name": name}
        for name in ["A", "B", "C", "D", "E"]
    ]


@pytest.mark.parametrize(
    "mode, expected",
    [
        (
            "progressive",
            {"A": 0.5, "B": 0, "C": 0, "D": 1, "E": 1},
        ),
        (
            "binary",
            {"A": 1, "B": 0, "C": 0, "D": 1, "E": 0},
        ),
        (
            "full",
            {"A": 1, "B": 1, "C": 1, "D": 1, "E": 1},
        ),
    ],
)
def test_regional_ratios(
    points,
    submaps,
    mode,
    expected,
):
    result = calculate_regional_ratios(
        points,
        submaps,
        pd.Timestamp("2026-06-15"),
        mode,
    )

    assert result == expected


def test_standard_default():
    assert resolve_color_mode(None) == "progressive"


def test_annual_default():
    assert resolve_color_mode(
        None,
        annual=True,
    ) == "binary"


def test_explicit_mode_override():
    assert resolve_color_mode(
        "full",
        annual=True,
    ) == "full"


def test_invalid_mode():
    with pytest.raises(ValueError):
        resolve_color_mode("invalid")

def test_manager_respects_full_mode(points, submaps):
    from plotting.plotting_manager import PlotManager

    manager = PlotManager.__new__(PlotManager)
    manager.points_gdf = points
    manager.submaps = submaps
    manager.color_mode = "full"
    manager.annual = False
    manager._find_ratios(pd.Timestamp("2026-06-15"))
    assert all(ratio == 1 for ratio in manager.ratios.values())


@pytest.mark.parametrize("mode", ["progressive", "binary", "full"])
def test_background_regions_keep_full_color(points, mode):
    regions = [
        {"Name": "B", "Background": True},
        {"Name": "E", "Background": True},
        {"Name": "UNVISITED"},
    ]
    ratios = calculate_regional_ratios(
        points, regions, pd.Timestamp("2026-06-15"), mode
    )
    assert ratios["B"] == ratios["E"] == 1.0
    assert ratios["UNVISITED"] == (0.0 if mode == "binary" else 1.0)


def test_annual_history_ratios_and_explicit_binary(points, submaps):
    points["previously_visited"] = [True, False, True, False, False]
    end = pd.Timestamp("2026-06-15")
    assert calculate_regional_ratios(points, submaps, end, "binary", annual_history=True) == {
        "A": 1.0, "B": .35, "C": 0.0, "D": 1.0, "E": 0.0}
    assert calculate_regional_ratios(points, submaps, end, "binary")["B"] == 0
