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

def save_chart(
    report: pd.DataFrame,
    target: Path,
    title: str,
) -> None:
    """Save a historical travel completion chart."""

    from matplotlib.figure import Figure

    if report.empty:
        raise ValueError(
            "No recorded visits to chart."
        )

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Create figure
    fig = Figure(
        figsize=(10, 5),
        layout="constrained",
    )

    ax = fig.subplots()

    # Convert reporting periods to calendar dates
    dates = report.index.to_timestamp(
        how="end"
    ).normalize()

    # Plot cumulative progress
    ax.step(
        dates,
        report["percent"],
        where="post",
        color="#146C72",
    )

    # Highlight latest completion value
    ax.scatter(
        dates[-1],
        report["percent"].iloc[-1],
        color="#146C72",
    )

    # Configure labels and axes
    ax.set(
        title=title,
        ylabel="Destinations visited (%)",
        ylim=(0, 100),
    )

    ax.grid(
        axis="y",
        alpha=0.25,
    )

    # Export figure
    fig.savefig(
        target,
        dpi=160,
        format="png",
    )