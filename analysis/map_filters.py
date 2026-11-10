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

def date_range_destinations(points, start, end):
    """Retain first visits within an inclusive calendar date range."""
    start = pd.Timestamp(start)
    end = pd.Timestamp(end)
    if start > end:
        raise ValueError("Start date must not exceed end date.")

    result = points.copy()
    first_dates = result.groupby(
        SITE_KEYS, dropna=False
    )["date"].transform("min")
    result["date"] = first_dates.where(
        first_dates.between(start, end)
    )
    return result
