"""Derive raster DPI from the map's smallest configured destination text."""

from math import ceil
from plotting.typography import effective_typography, glyph_height_points


def required_dpi(metadata):
    """Round up to a DPI step, subject to configurable output bounds."""
    config = metadata.get("Rendering", {})
    typography = effective_typography(metadata["Labels"])
    height = glyph_height_points(typography, config.get("Measurement Text", "x"))
    if height <= 0:
        raise ValueError("Label measurement glyph must have positive height.")
    target = config.get("Minimum Label Pixel Height", 14)
    minimum = config.get("Minimum DPI", 300)
    maximum = config.get("Maximum DPI", 600)
    step = config.get("DPI Step", 25)
    needed = ceil((72 * target / height) / step) * step
    return min(maximum, max(minimum, needed))


def resolve_png_dpi(metadata, args):
    if getattr(args, "preview", False):
        return 100
    if getattr(args, "dpi", None) is not None:
        return args.dpi
    if getattr(args, "auto_dpi", False):
        return required_dpi(metadata)
    return 100 * args.scale
