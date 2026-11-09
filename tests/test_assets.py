import io
from unittest.mock import patch

import numpy as np
from PIL import Image

from plotting.assets import AssetCache


def test_cache_geometries(tmp_path):
    cache = AssetCache()
    with patch("plotting.assets.gpd.read_file") as read:
        a = cache.geometry(tmp_path / "test.shp")
        b = cache.geometry(tmp_path / "test.shp")
        assert a is b
        read.assert_called_once()


def test_cache_overlays_by_size(tmp_path):
    cache = AssetCache()
    buffer = io.BytesIO()
    Image.new("RGBA", (4, 4)).save(buffer, format="PNG")
    with patch("plotting.assets.cairosvg.svg2png", return_value=buffer.getvalue()) as convert:
        first = cache.overlay(tmp_path / "test.svg")
        second = cache.overlay(tmp_path / "test.svg")
        cache.overlay(tmp_path / "test.svg", width=10)
        assert first is second
        assert convert.call_count == 2


def test_flag_cache_returns_independent_rgba(tmp_path):
    cache = AssetCache()
    with patch("plotting.assets.mpimg.imread", return_value=np.ones((4, 4, 3))) as read:
        first = cache.flag(tmp_path / "flag.png")
        first[:, :, 3] = 0
        second = cache.flag(tmp_path / "flag.png")
        assert second.shape == (4, 4, 4)
        assert np.all(second[:, :, 3] == 1)
        read.assert_called_once()
