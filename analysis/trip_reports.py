"""List saved trips and summarize first discoveries within a trip."""

import pandas as pd

from analysis.travel_stats import export_csv, first_visits, first_visits_with_categories


def ordered_trips(trips):
    """Sort trips chronologically, with their IDs as a stable tie breaker."""
    return sorted(trips.values(), key=lambda trip: (trip.start, trip.key))


def print_trip_catalog(trips):
    """Display saved trip IDs, titles, dates and map settings."""
    if not trips:
        print("No saved trips.")
        return

    print("Saved trips")
    for trip in ordered_trips(trips):
        print(
            f"{trip.key} | {trip.title} | {trip.start} to {trip.end} | "
            f"{trip.map.upper()} | scale {trip.scale} | {trip.color_mode}"
        )


def trip_destinations(points, start, end):
    """Return unique first-visited destinations within the inclusive range."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start > end:
        raise ValueError("Start date must not exceed end date.")

    dates = first_visits(points)
    selected = dates[dates.between(start, end)].reset_index()
    if "category" in points:
        sites = first_visits_with_categories(points)
        selected = sites.loc[sites["date"].between(start, end)].copy()
    return selected.sort_values(
        ["date", "submap", "name", "latitude", "longitude"],
        kind="stable",
    ).reset_index(drop=True)


def print_trip_summary(points, args):
    """Print trip statistics and optionally export the destination details."""
    destinations = trip_destinations(points, args.start_date, args.end_date)
    days = (args.end_date - args.start_date).days + 1
    regions = destinations.groupby("submap").size()
    active_days = destinations["date"].dt.normalize().nunique()

    print(f"Trip: {args.title} ({args.trip})")
    print(f"Map: {args.map.upper()}")
    print(f"Dates: {args.start_date} to {args.end_date}")
    print(f"Calendar days: {days}")
    print(f"New destinations: {len(destinations)}")
    print(f"Regions with new destinations: {len(regions)}")
    print(f"Days with new destinations: {active_days}")

    if destinations.empty:
        print("No newly visited destinations in this date range.")
    else:
        print("\nNew destinations by region:")
        for region, count in regions.items():
            print(f"  {region}: {count}")
        if "category" in destinations:
            print("\nNew destinations by category:")
            for category, count in destinations.groupby("category").size().items():
                print(f"  {category}: {count}")
        print("\nNew destinations:")
        for row in destinations.itertuples(index=False):
            print(f"  {row.date.date()} | {row.submap} | {row.name}")

    if args.csv:
        export_csv(destinations, args.csv)
        print(f"Trip destinations saved to {args.csv}")

    return destinations
