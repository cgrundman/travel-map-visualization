from pathlib import Path

import pandas as pd

SITE_KEYS = [
    "submap",
    "name",
    "latitude",
    "longitude",
]


def first_visits(points: pd.DataFrame) -> pd.Series:
    """Return the earliest recorded visit for each destination."""

    return points.groupby(
        SITE_KEYS,
        dropna=False,
    )["date"].min()

def remaining_destinations(points: pd.DataFrame) -> pd.DataFrame:
    """Return all unique destinations without a recorded visit."""

    dates = first_visits(points)

    remaining = dates[dates.isna()]

    return remaining.reset_index()[SITE_KEYS]

def regional_completion(points: pd.DataFrame) -> pd.DataFrame:
    """Calculate travel completion statistics by submap."""

    sites = first_visits(points)

    result = sites.groupby(level="submap").agg(
        total="size",
        visited="count",
    )

    result["remaining"] = (
        result["total"] - result["visited"]
    )

    result["percent"] = (
        100 * result["visited"] / result["total"]
    ).round(1)

    return result

def first_visits_with_categories(points):
    """Return one first-visit record per unique destination with its category."""
    dates = first_visits(points).reset_index()
    if "category" not in points:
        return dates.assign(category="uncategorized")
    categories = points[SITE_KEYS + ["category"]].drop_duplicates()
    return dates.merge(categories, on=SITE_KEYS, how="left", validate="one_to_one")


def category_completion(points):
    """Calculate unique destination counts and completion by category."""
    sites = first_visits_with_categories(points)
    result = sites.groupby("category")["date"].agg(total="size", visited="count")
    result["remaining"] = result["total"] - result["visited"]
    result["percent"] = (100 * result["visited"] / result["total"]).round(1)
    return result


def print_completion(points: pd.DataFrame, path: str):
    """Print regional and overall travel completion."""

    stats = regional_completion(points)

    total = stats["total"].sum()
    visited = stats["visited"].sum()
    remaining = total - visited

    percentage = 100 * visited / total if total else 0

    print(f"\nTravel Statistics — {path.upper()}")
    print("-" * 50)

    print(stats.to_string())

    print("-" * 50)
    print(f"Total locations:     {total}")
    print(f"Visited locations:   {visited}")
    print(f"Remaining locations: {remaining}")
    print(f"Completion:          {percentage:.1f}%")
    if "category" in points:
        print("\nCompletion by category:")
        print(category_completion(points).to_string())
    print()

def filter_submap(
    points: pd.DataFrame,
    code: str,
) -> pd.DataFrame:
    """Filter destinations by submap identifier."""

    selected = points[points["submap"] == code]

    if selected.empty:
        raise ValueError(
            f"No destinations found for submap '{code}'."
        )

    return selected

def new_destinations(
    points: pd.DataFrame,
    frequency: str = "Y",
) -> pd.Series:
    """Count newly visited destinations by calendar period."""

    dates = first_visits(points).dropna()

    periods = dates.dt.to_period(frequency)

    counts = dates.groupby(periods).size()

    return counts.rename("new_destinations")

def cumulative_progress(
    points: pd.DataFrame,
    frequency: str = "Y",
) -> pd.DataFrame:
    """Calculate cumulative destination completion over time."""

    counts = new_destinations(points, frequency)

    # Include periods without new destinations
    if not counts.empty:
        periods = pd.period_range(
            start=counts.index.min(),
            end=counts.index.max(),
            freq=frequency,
            name="date",
        )

        counts = counts.reindex(
            periods,
            fill_value=0,
        )

    # Create progress table
    report = counts.to_frame()

    # Calculate cumulative visited destinations
    report["visited"] = counts.cumsum()

    # Calculate completion percentage
    total = len(first_visits(points))

    report["percent"] = (
        100 * report["visited"] / total
    ).round(1)

    return report

def export_csv(
    report: pd.DataFrame,
    target: Path,
) -> None:
    """Export a travel statistics report to CSV."""

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report.to_csv(
        target,
        index=False,
    )