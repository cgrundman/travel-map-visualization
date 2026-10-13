from pathlib import Path  # noqa: I001

import pandas as pd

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