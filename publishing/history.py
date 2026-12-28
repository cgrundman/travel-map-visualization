"""Website month-end snapshots; keep local period-review rendering unchanged."""
from copy import deepcopy
from pathlib import Path

import pandas as pd

from analysis.travel_stats import SITE_KEYS
from utils.output_paths import web_asset_path


def publication_asset_path(code, kind, key):
    """Distinguish cumulative website snapshots from local month-in-review maps."""
    if kind == "month":
        return Path(code) / "history" / "month" / f"{key}.webp"
    return web_asset_path(code, kind, key)


def month_snapshot(points, end):
    """One marker per destination; mark all first visits through month-end.

    Use a shared earlier date for the visited class: no arbitrary active-day
    marker on the last day of the month. Later/unknown destinations remain
    present in each region's denominator and display as unvisited.
    """
    snapshot = points.copy()
    first = snapshot.groupby(SITE_KEYS, dropna=False)["date"].transform("min")
    cutoff = pd.Timestamp(end)
    snapshot["date"] = (cutoff - pd.Timedelta(days=1))
    snapshot["date"] = snapshot["date"].where(first.le(cutoff))
    return snapshot.drop_duplicates(SITE_KEYS).reset_index(drop=True)


def snapshot_metadata(metadata, code, key):
    """Override only the monthly publication appearance, not saved map metadata."""
    metadata = deepcopy(metadata)
    for text in metadata["Text"]:
        if text["type"] == "Subtitle":
            text["text"] = f"Through {key}"
    colors = metadata["Colors"]
    review = metadata.get("Annual Review", {})
    # Reuse the annual review's legible prior-visit colors where available.
    if code == "eu":
        colors["visited"] = review.get("Previous Marker Color", "#b2c29c")
        colors["unvisited"] = review.get("Unvisited Marker Color", "#777b70")
    elif code == "us":
        colors.update(visited="#f0e2b6", unvisited="#918777")
    elif code == "de":
        colors.update(visited="#a34638", unvisited="#b3a68a")
    colors.update(metadata.get("History", {}).get("Colors", {}))
    return metadata
