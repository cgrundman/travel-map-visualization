from pathlib import Path
from unittest.mock import Mock

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from metadata.meta_loader import MetaLoader
from plotting.plotting_manager import PlotManager


@pytest.mark.parametrize("code", ["de", "ir"])
def test_expansion_foreground_above_overlay(code):
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / code)).load()
    points = gpd.GeoDataFrame(
        geometry=gpd.GeoSeries([], crs="EPSG:4326")
    )
    manager = PlotManager(
        points, meta["Submaps"], meta["Expansions"][:1],
        meta, str(root / code), 1,
    )
    manager._plot_submaps = Mock()
    manager.assets.overlay = Mock(return_value=np.zeros((2, 2, 4), dtype=np.uint8))
    manager.destination_renderer.render = Mock()

    fig, ax = plt.subplots()
    try:
        manager._plot_expansions(ax, pd.Timestamp("2026-12-31"), points, 50)
        inset = fig.axes[1]
        assert len(inset.images) == 1
        overlay_order = inset.images[0].get_zorder()
        assert inset.texts
        assert all(label.get_zorder() > overlay_order for label in inset.texts)
        assert inset.patches[-1].get_zorder() > overlay_order
        assert manager.destination_renderer.render.call_args.kwargs["zorder"] > overlay_order
    finally:
        plt.close(fig)


def test_expansion_uses_local_typography_and_grid():
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "de")).load()
    expansion = meta["Expansions"][0]
    expansion["Labels"] = {"Grid": {"Cell Height": 4, "Cell Width": 2, "Glyph Height Ratio": .7}}
    points = gpd.GeoDataFrame(geometry=gpd.GeoSeries([], crs="EPSG:4326"))
    manager = PlotManager(points, meta["Submaps"], [expansion], meta, str(root / "de"), 1)
    manager._plot_submaps = Mock()
    manager.assets.overlay = Mock(return_value=np.zeros((2, 2, 4), dtype=np.uint8))
    manager.destination_renderer.render = Mock()
    fig, ax = plt.subplots()
    try:
        manager._plot_expansions(ax, pd.Timestamp("2026-12-31"), points, 50)
        assert manager.inset_grid_settings[fig.axes[1]]["Cell Height"] == 4
        assert manager.destination_renderer.render.call_args.kwargs["typography"]["Font Size"] < manager.destination_renderer.typography["Font Size"]
    finally:
        plt.close(fig)


def test_aligned_insets_keep_actual_dimensions_and_equal_gaps():
    from mpl_toolkits.axes_grid1.inset_locator import inset_axes
    from plotting.inset_layout import align_inset_rows

    fig, main = plt.subplots(figsize=(12, 17), dpi=100)
    try:
        axes = {}
        for i, name in enumerate("ABCDE"):
            ax = inset_axes(main, width="15%", height="15%", loc="lower left",
                            bbox_to_anchor=(i * .17, .5, 1, 1), bbox_transform=main.transAxes)
            ax.set(xlim=(0, i+2), ylim=(0, 3), aspect="equal")
            axes[name] = ax
        fig.draw_without_rendering()
        original = {name: ax.get_position().size.copy() for name, ax in axes.items()}
        align_inset_rows(fig, main, axes, {"Gap Points": 4, "Margin Points": 3,
                         "Top Rows": [["A", "B"], ["C"]], "Bottom Row": ["D", "E"]})
        fig.draw_without_rendering()
        a, b, c, d, e = (axes[name].get_position() for name in "ABCDE")
        for name, ax in axes.items():
            assert ax.get_position().size == pytest.approx(original[name])
        w, h = fig.get_size_inches() * 72
        assert a.y1 == pytest.approx(b.y1)
        assert a.x0 == pytest.approx(c.x0)
        assert (min(a.y0, b.y0) - c.y1) * h == pytest.approx(4)
        assert (b.x0 - a.x1) * w == pytest.approx(4)
        assert d.y0 == pytest.approx(e.y0)
        assert (e.x0 - d.x1) * w == pytest.approx(4)
        assert (d.y0 - main.get_position().y0) * h == pytest.approx(3)
    finally:
        plt.close(fig)


def test_europe_review_legend_is_structured_and_above_markers():
    from matplotlib.offsetbox import HPacker
    from plotting.review_legend import plot_review_legend
    from plotting.typography import effective_typography

    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "eu")).load()
    review = meta["Annual Review"]
    fig, ax = plt.subplots()
    try:
        legend = plot_review_legend(ax, review["Legend"], review, meta["Colors"],
                                    effective_typography(meta["Labels"]))
        fig.draw_without_rendering()
        assert legend in ax.artists
        assert legend.get_zorder() > 71
        rows = [row for row in legend.get_child().get_children() if isinstance(row, HPacker)]
        assert [row.get_children()[1].get_text() for row in rows] == [
            "New visit (label)", "Earlier visit", "Not yet visited"
        ]
        assert legend.get_window_extent(fig.canvas.get_renderer()).width > 0
        assert meta["Text Styles"]["Water Label"]["fontfamily"] == "DejaVu Sans"
    finally:
        plt.close(fig)
