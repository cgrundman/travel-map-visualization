"""Derive raster DPI from the map's smallest configured destination text."""

from math import ceil

from plotting.typography import (
    effective_typography,
    expansion_labels,
    glyph_height_points,
)


def dpi_details(metadata):
    """Use the smallest glyph across the main map and all configured insets."""
    config = metadata.get("Rendering", {})
    labels = metadata["Labels"]
    styles = [effective_typography(labels)]
    styles.extend(effective_typography(expansion_labels(labels, expansion))
                  for expansion in metadata.get("Expansions", []))
    height = min(glyph_height_points(style, config.get("Measurement Text", "x")) for style in styles)
    target = config.get("Minimum Label Pixel Height", 14)
    minimum = config.get("Minimum DPI", 300)
    maximum = config.get("Maximum DPI", 600)
    step = config.get("DPI Step", 25)
    needed = ceil((72 * target / height) / step) * step
    dpi = int(min(maximum, max(minimum, needed)))
    return {"dpi": dpi, "uncapped_dpi": needed, "glyph_height_pt": height,
            "achieved_pixels": height * dpi / 72, "target_pixels": target}


def required_dpi(metadata):
    return dpi_details(metadata)["dpi"]


def resolve_png_dpi(metadata, args):
    if getattr(args, "preview", False):
        return 100
    if getattr(args, "dpi", None) is not None:
        return args.dpi
    if getattr(args, "auto_dpi", False):
        return required_dpi(metadata)
    return 100 * args.scale


def web_dpi_details(metadata):
    """Lower the raster target for web delivery without altering typography."""
    config = metadata.get("Rendering", {})
    return dpi_details({
        **metadata,
        "Rendering": {**config,
                      "Minimum Label Pixel Height": config.get("Web Minimum Label Pixel Height", 10),
                      "Minimum DPI": config.get("Web Minimum DPI", 150),
                      "Maximum DPI": config.get("Web Maximum DPI", 450)},
    })


def resolve_web_dpi(metadata, args):
    return args.dpi if getattr(args, "dpi", None) is not None else web_dpi_details(metadata)["dpi"]
