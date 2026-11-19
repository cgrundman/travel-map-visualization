from unittest.mock import Mock

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from plotting.destinations import (
    DestinationRenderer,
    classify_destinations,
)


@pytest.fixture
def current_date():
    return pd.Timestamp("2026-06-15")


@pytest.fixture
def points():
    return gpd.GeoDataFrame(
        {
            "name": [
                "Unvisited",
                "Visited",
                "Active",
                "Future",
            ],
            "latitude": [51.0, 52.0, 53.0, 54.0],
            "longitude": [9.0, 10.0, 11.0, 12.0],
            "date": pd.to_datetime([
                None,
                "2026-05-01",
                "2026-06-15",
                "2026-07-01",
            ]),
        },
        geometry=gpd.points_from_xy(
            [9.0, 10.0, 11.0, 12.0],
            [51.0, 52.0, 53.0, 54.0],
        ),
        crs="EPSG:4326",
    )


@pytest.fixture
def make_renderer():
    def create(scale=1, annual=False, label_mode=None):
        return DestinationRenderer(
            colors={
                "unvisited": "#aaaaaa",
                "visited": "#444444",
                "active": "#ffffff",
                "bg_land": "#dddddd",
            },
            labels={
                "Marker Size": 20,
                "Marker Border": 1,
            },
            scale=scale,
            annual=annual,
            label_mode=label_mode,
        )

    return create

@pytest.mark.parametrize(
    "index, expected",
    [
        (0, "unvisited"),
        (1, "visited"),
        (2, "active"),
        (3, "unvisited"),
    ],
)
def test_classification(
    points,
    current_date,
    index,
    expected,
):
    masks = classify_destinations(
        points,
        current_date,
    )

    assert masks[expected].iloc[index]


def test_mutually_exclusive_states(points, current_date):
    masks = classify_destinations(
        points,
        current_date,
    )

    counts = pd.DataFrame(masks).sum(axis=1)

    assert counts.eq(1).all()


def test_empty_classification(points, current_date):
    masks = classify_destinations(
        points.iloc[:0],
        current_date,
    )

    assert all(mask.empty for mask in masks.values())

def test_annual_rendering(
    points,
    current_date,
    make_renderer,
):
    renderer = make_renderer(
        scale=1,
        annual=True,
    )

    renderer._plot_points = Mock()
    renderer._plot_labels = Mock()

    renderer.render(
        Mock(),
        points,
        current_date,
        zorder=70,
    )

    renderer._plot_points.assert_called_once()
    renderer._plot_labels.assert_called_once()

    marker_points = (
        renderer._plot_points.call_args.args[1]
    )

    label_points = (
        renderer._plot_labels.call_args.args[1]
    )

    assert set(marker_points["name"]) == {
        "Unvisited",
        "Future",
    }

    assert set(label_points["name"]) == {
        "Visited",
        "Active",
    }


def test_standard_small_map(
    points,
    current_date,
    make_renderer,
):
    renderer = make_renderer(scale=1)

    renderer._plot_points = Mock()
    renderer._plot_labels = Mock()

    renderer.render(
        Mock(),
        points,
        current_date,
        zorder=70,
    )

    assert renderer._plot_points.call_count == 3
    renderer._plot_labels.assert_not_called()


def test_standard_large_map(
    points,
    current_date,
    make_renderer,
):
    renderer = make_renderer(scale=3)

    renderer._plot_points = Mock()
    renderer._plot_labels = Mock()

    renderer.render(
        Mock(),
        points,
        current_date,
        zorder=70,
    )

    assert renderer._plot_points.call_count == 3
    renderer._plot_labels.assert_not_called()


@pytest.mark.parametrize("mode, expected", [
    ("none", set()), ("active", {"Active"}),
    ("period", {"Visited", "Active"}), ("all", {"Visited", "Active"}),
])
def test_label_modes_preserve_markers(points, current_date, make_renderer, mode, expected):
    renderer = make_renderer(scale=5, annual=True, label_mode=mode)
    renderer._plot_points = Mock()
    renderer._plot_labels = Mock()
    renderer.render(Mock(), points, current_date, zorder=70)
    labels = set()
    if renderer._plot_labels.called:
        labels = set(renderer._plot_labels.call_args.args[1]["name"])
    markers = {name for call in renderer._plot_points.call_args_list
               for name in call.args[1]["name"]}
    assert labels == expected
    assert markers == set(points["name"]) - expected


def test_empty_rendering(
    points,
    current_date,
    make_renderer,
):
    renderer = make_renderer()

    renderer._plot_points = Mock()
    renderer._plot_labels = Mock()

    renderer.render(
        Mock(),
        points.iloc[:0],
        current_date,
        zorder=70,
    )

    renderer._plot_points.assert_not_called()
    renderer._plot_labels.assert_not_called()

def test_missing_label_coordinates(
    points,
    make_renderer,
):
    renderer = make_renderer()

    fig, ax = plt.subplots()

    try:
        renderer._plot_labels(
            ax,
            points.iloc[[1]],
            zorder=70,
        )

        assert len(ax.texts) == 1

        assert ax.texts[0].get_position() == (
            10.0,
            52.0,
        )

        assert ax.texts[0].get_text() == "Visited"

    finally:
        plt.close(fig)

def test_default_typography(make_renderer):
    renderer = make_renderer()

    assert renderer.typography["Font Size"] == 5.5
    assert renderer.typography["Font Color"] == "black"
    assert renderer.typography["Outline Width"] == 1


def test_custom_typography(points):
    renderer = DestinationRenderer(
        colors={
            "active": "#ffffff",
            "bg_land": "#dddddd",
        },
        labels={
            "Marker Size": 10,
            "Marker Border": 1,
            "Typography": {
                "Font Size": 8,
                "Font Family": "DejaVu Serif",
                "Font Color": "#334455",
                "Font Weight": "bold",
            },
        },
        scale=3,
    )

    fig, ax = plt.subplots()

    try:
        renderer._plot_labels(
            ax,
            points.iloc[[1]],
            zorder=70,
        )

        label = ax.texts[0]

        assert label.get_fontsize() == 8
        assert label.get_color() == "#334455"
        assert label.get_fontweight() == "bold"
        assert label.get_fontfamily() == ["DejaVu Serif"]

        # Unspecified values retain their defaults
        assert renderer.typography["Outline Width"] == 1

    finally:
        plt.close(fig)