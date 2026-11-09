"""Cache static geographic and decorative assets for one rendering run."""

import io
from pathlib import Path

import cairosvg
import geopandas as gpd
import matplotlib.image as mpimg
import numpy as np
from PIL import Image


class AssetCache:
    def __init__(self):
        self._geometry = {}
        self._overlays = {}
        self._flags = {}

    def geometry(self, path):
        """Return cached geographic boundaries for read-only plotting."""
        key = Path(path).resolve()
        if key not in self._geometry:
            self._geometry[key] = gpd.read_file(key)
        return self._geometry[key]

    def overlay(self, path, width=4000, height=3500):
        """Rasterize each SVG and size combination once."""
        key = (Path(path).resolve(), width, height)
        if key not in self._overlays:
            png = cairosvg.svg2png(
                url=str(key[0]), output_width=width, output_height=height
            )
            with Image.open(io.BytesIO(png)) as image:
                self._overlays[key] = np.array(image.convert("RGBA"))
        return self._overlays[key]

    def flag(self, path):
        """Return a copy because flag alpha changes with every frame."""
        key = Path(path).resolve()
        if key not in self._flags:
            img = mpimg.imread(key)
            if img.shape[-1] == 3:
                img = np.dstack([img, np.ones(img.shape[:2], dtype=img.dtype)])
            self._flags[key] = img
        return self._flags[key].copy()
