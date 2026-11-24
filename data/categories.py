"""Controlled vocabulary for destination classifications."""

CATEGORY_CODES = (
    "city", "town", "castle", "palace", "museum", "religious",
    "nature", "historic", "other", "uncategorized",
)
DEFAULT_CATEGORY = "uncategorized"


def normalize_categories(points):
    """Populate optional category values and reject unsupported categories."""
    if "category" not in points:
        points["category"] = DEFAULT_CATEGORY
        return
    categories = (
        points["category"].astype("string").fillna("").str.strip().str.lower()
        .replace("", DEFAULT_CATEGORY)
    )
    invalid = ~categories.isin(CATEGORY_CODES)
    if invalid.any():
        values = sorted(categories[invalid].unique())
        raise ValueError(f"Unknown destination categories: {', '.join(values)}.")
    points["category"] = categories

    # Categories describe a site, not a particular visit.
    keys = ["submap", "name", "latitude", "longitude"]
    conflicts = points.groupby(keys, dropna=False)["category"].transform("nunique").gt(1)
    if conflicts.any():
        names = ", ".join(sorted(points.loc[conflicts, "name"].unique()))
        raise ValueError(f"Conflicting destination categories: {names}.")


def filter_categories(points, categories):
    """Select the union of requested categories without modifying source data."""
    if not categories:
        return points
    return points.loc[points["category"].isin(categories)].copy()
