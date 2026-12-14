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


def test_annual_binary_ignores_previous_visit_mask(points, submaps):
    points["previously_visited"] = [True, False, True, False, False]
    end = pd.Timestamp("2026-06-15")
    assert calculate_regional_ratios(points, submaps, end, "binary") == {
        "A": 1.0, "B": 0.0, "C": 0.0, "D": 1.0, "E": 0.0}


def test_annual_uses_each_assigned_submap_color(points, submaps):
    from unittest.mock import Mock

    from matplotlib.colors import to_hex

    from plotting.plotting_manager import PlotManager

    manager = PlotManager.__new__(PlotManager)
    manager.points_gdf = points.assign(previously_visited=[True, False, True, False, False])
    manager.submaps = [{**region, "Color": color} for region, color in zip(
        submaps, ["#946839", "#515747", "#71443a", "#243140", "#71443a"], strict=True)]
    manager.color_mode = resolve_color_mode(None, annual=True)
    manager.year_review = True
    # Even annual review styling cannot override the assigned region colors.
    manager.review_style = {"Current Region Color": "#ffffff", "Previous Region Color": "#ffff00"}
    manager.colors = {"map_dark": "#3b3a38", "bg_water": "#111e27"}
    manager.plotting = {"Plotting Area": {"xlims": [0, 10], "ylims": [0, 10]}}
    manager.borders = {"Submap": [], "Water": []}
    manager.path = "test"
    geometries = [Mock() for _ in submaps]
    manager.assets = Mock()
    manager.assets.geometry.side_effect = geometries

    manager._find_ratios(pd.Timestamp("2026-06-15"))
    manager._plot_submaps(Mock(), manager.submaps, zorder=30)

    fills = [to_hex(geom.plot.call_args.kwargs["facecolor"]) for geom in geometries]
    assert fills == ["#946839", "#3b3a38", "#3b3a38", "#243140", "#3b3a38"]
