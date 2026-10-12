import pandas as pd

from analysis.travel_stats import SITE_KEYS


def annual_destinations(
    points: pd.DataFrame,
    year: int,
) -> pd.DataFrame:
    """
    Retain visit dates only for destinations
    first visited during the selected year.
    """

    result = points.copy()

    first_dates = result.groupby(
        SITE_KEYS,
        dropna=False,
    )["date"].transform("min")

    result["date"] = first_dates.where(
        first_dates.dt.year == year
    )

    return result