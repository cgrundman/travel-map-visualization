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
