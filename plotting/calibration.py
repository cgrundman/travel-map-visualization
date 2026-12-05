"""Compare grid/font candidates using identical annual map data and preview DPI."""

import csv
import json
from argparse import Namespace
from copy import deepcopy
from pathlib import Path

from analysis.map_filters import annual_destinations
from metadata.meta_loader import MetaLoader
from plotting.assets import AssetCache
from plotting.render import render_single_map
from plotting.resolution import dpi_details
from plotting.typography import effective_typography, expansion_labels


def candidates(metadata, heights=(4, 5, 6), ratios=(.7, .8), expansion_index=None):
    """Include a baseline and vary height and ratio independently."""
    yield "baseline", deepcopy(metadata)
    for height in heights:
        for ratio in ratios:
            config = deepcopy(metadata)
            target = config["Labels"] if expansion_index is None else config["Expansions"][expansion_index].setdefault("Labels", {})
            target.setdefault("Grid", {}).update({
                "Enabled": True, "Cell Height": height, "Cell Width": height / 2,
                "Glyph Height Ratio": ratio,
            })
            yield f"h{height:g}_r{round(ratio * 100)}", config


def calibrate_labels(points, args):
    if not annual_destinations(points, args.year)["date"].notna().any():
        raise SystemExit("No visited destinations in the calibration year.")
    original = MetaLoader(args.map).load()
    expansion_index = getattr(args, "calibrate_expansion", None)
    if expansion_index is not None and expansion_index >= len(original["Expansions"]):
        raise SystemExit("Expansion index out of range.")
    directory = (args.output_dir or Path("previews/calibration")) / f"{args.map}_{args.year}"
    if expansion_index is not None:
        directory = directory / f"expansion_{expansion_index}"
    directory.mkdir(parents=True, exist_ok=True)
    assets = AssetCache()
    rows = []
    for name, metadata in candidates(original, expansion_index=expansion_index):
        request = Namespace(**vars(args))
        request.preview = True
        request.scale = 1
        request.dpi = None
        request.output_dir = directory
        request.name = name
        request.label_placement = "grid"
        request.label_debug = True
        report = render_single_map(points, request, assets=assets, metadata=metadata)
        labels = metadata["Labels"]
        if expansion_index is not None:
            labels = expansion_labels(labels, metadata["Expansions"][expansion_index])
        grid = labels["Grid"]
        typography = effective_typography(labels)
        if report is None:
            raise RuntimeError("No destination labels were rendered for calibration.")
        dpi = dpi_details(metadata)
        rows.append({"candidate": name, "cell_width_pt": grid["Cell Width"],
                     "cell_height_pt": grid["Cell Height"], "glyph_ratio": grid.get("Glyph Height Ratio", ""),
                     "font_size_pt": round(typography.get("Font Size", 5.5), 3),
                     "required_dpi": dpi["dpi"], "uncapped_dpi": dpi["uncapped_dpi"],
                     "glyph_pixels_at_dpi": round(dpi["achieved_pixels"], 2), "labels": report["placed"],
                     "moved": report["moved"], "unresolved": len(report["unresolved"]),
                     **{metric: round(report[metric], 3) for metric in (
                         "conflicting_labels", "overlap_pairs", "obstacle_conflicts", "leader_lines",
                         "mean_displacement_pt", "max_displacement_pt")},
                     "axis_metrics": json.dumps(report["axes"]),
                     "unresolved_names": " | ".join(report["unresolved"])})
    with (directory / "comparison.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Calibration previews and comparison saved to {directory}")
    return rows
