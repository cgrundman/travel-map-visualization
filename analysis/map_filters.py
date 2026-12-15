import pandas as pd

from analysis.travel_stats import SITE_KEYS


def annual_destinations(
    points: pd.DataFrame,
    year: int,
) -> pd.DataFrame:
    """
    Retain first visits in the selected year and mark older first visits.

    The separate history mask keeps the period date filter intact.
    """

    return date_range_destinations(points, f"{year:04d}-01-01", f"{year:04d}-12-31")


def date_range_destinations(points, start, end):
    """Retain first visits in an inclusive period and mark earlier first visits."""
    start = pd.Timestamp(start)
    end = pd.Timestamp(end)
    if start > end:
        raise ValueError("Start date must not exceed end date.")

    result = points.copy()
    first_dates = result.groupby(
        SITE_KEYS, dropna=False
    )["date"].transform("min")
    result["previously_visited"] = first_dates.lt(start).fillna(False)
    result["date"] = first_dates.where(
        first_dates.between(start, end)
    )
    return result
