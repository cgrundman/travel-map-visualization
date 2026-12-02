"""Translate grid height into font size using a measured glyph sample."""

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath


def glyph_height_points(typography, sample="x"):
    prop = FontProperties(family=typography.get("Font Family", "DejaVu Sans"),
                          weight=typography.get("Font Weight", "normal"),
                          size=typography.get("Font Size", 5.5))
    height = TextPath((0, 0), sample, prop=prop, usetex=False).get_extents().height
    if not height > 0 or height == float("inf"):
        raise ValueError("Label measurement glyph must have positive finite height.")
    return height


def effective_typography(labels):
    """Keep explicit font sizes unless a grid glyph ratio is configured.

    Hg represents both ascenders and descenders; raster DPI can separately
    measure the lowercase x-height. Outlines and padding are collision margins.
    """
    style = dict(labels.get("Typography", {}))
    grid = labels.get("Grid", {})
    if "Glyph Height Ratio" in grid:
        unit = glyph_height_points({**style, "Font Size": 1}, grid.get("Fit Text", "Hg"))
        style["Font Size"] = grid.get("Cell Height", 8) * grid["Glyph Height Ratio"] / unit
    return style


def expansion_labels(base, expansion):
    """Merge independent inset grid and typography overrides without mutating metadata."""
    overrides = expansion.get("Labels", {})
    grid = {**base.get("Grid", {}), **overrides.get("Grid", {})}
    typography = {**base.get("Typography", {}), **overrides.get("Typography", {})}
    if "Font Size" in overrides.get("Typography", {}) and "Glyph Height Ratio" not in overrides.get("Grid", {}):
        grid.pop("Glyph Height Ratio", None)
    return {**base, "Grid": grid, "Typography": typography}
