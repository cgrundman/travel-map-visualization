import argparse
import datetime
from pathlib import Path

import pandas as pd

from analysis.map_filters import annual_destinations
from analysis.travel_stats import (
    cumulative_progress,
    export_csv,
    filter_submap,
    new_destinations,
    print_completion,
    regional_completion,
    remaining_destinations,
    save_chart,
)
from data.points_loader import PointsLoader
from metadata.meta_loader import MetaLoader
from plotting.gif_generator import GifGenerator
from plotting.plotting_manager import PlotManager
from utils.file_utils import ensure_directory_exists

# Output configuration
small_map = True
small_gif = False
large_map = False

# Ensure output folders exist
ensure_directory_exists("plots/temp")
ensure_directory_exists("plots")
ensure_directory_exists("gifs")

def parse_args():
    """Parse command-line arguments for map generation."""

    parser = argparse.ArgumentParser(
        description="Generate personalized travel maps."
    )

    parser.add_argument(
        "--map",
        "-m",
        type=str.lower,
        choices=["us", "de", "eu", "ir"],
        default="eu",
        help="Select the map to generate (default: eu).",
    )

    parser.add_argument(
        "--scale",
        "-s",
        type=int,
        choices=range(1, 6),
        default=1,
        help="Set rendering scale from 1 to 5 (default: 1).",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str.lower,
        choices=["png", "gif", "both"],
        default="png",
        help="Select output format (default: png).",
    )

    parser.add_argument(
        "--duration",
        "-d",
        type=int,
        default=200,
        help="GIF frame duration in milliseconds (default: 200).",
    )

    parser.add_argument(
        "--submap",
        type=str.upper,
        help="Limit travel reports to a specific submap.",
    )

    parser.add_argument(
        "--cumulative",
        action="store_true",
        help="Calculate cumulative travel completion.",
    )

    parser.add_argument(
        "--csv",
        type=Path,
        help="Export travel statistics to a CSV file.",
    )

    parser.add_argument(
        "--chart",
        type=Path,
        help="Save a cumulative completion chart as PNG.",
    )

    map_period = parser.add_mutually_exclusive_group()

    map_period.add_argument(
        "--date",
        type=datetime.date.fromisoformat,
        help="Render a map as of YYYY-MM-DD.",
    )

    map_period.add_argument(
        "--year",
        type=int,
        help="Render destinations first visited in a year.",
    )

    reports = parser.add_mutually_exclusive_group()

    reports.add_argument(
        "--stats",
        "-st",
        action="store_true",
        help="Display travel statistics without rendering a map.",
    )

    reports.add_argument(
        "--remaining",
        action="store_true",
        help="List all unvisited destinations.",
    )

    reports.add_argument(
        "--annual",
        action="store_true",
        help="Display newly visited destinations per year.",
    )

    reports.add_argument(
        "--monthly",
        action="store_true",
        help="Display newly visited destinations per month.",
    )

    args = parser.parse_args()

    if args.chart:
        args.cumulative = True

    if args.cumulative and (args.stats or args.remaining):
        parser.error(
            "Cumulative progress requires a time report."
        )

    if args.cumulative and not args.monthly:
        args.annual = True

    if (
        args.csv
        and args.chart
        and args.csv.resolve() == args.chart.resolve()
    ):
        parser.error(
            "Choose different CSV and chart paths."
        )

    if args.duration < 10:
        parser.error(
            "Frame duration must be at least 10 ms."
        )

    if args.year is not None and not 1678 <= args.year <= 2261:
        parser.error("Year must be between 1678 and 2261.")

    if args.date or args.year is not None:
        if args.output != "png":
            parser.error(
                "Historical maps require PNG output."
            )

        if (
            args.stats
            or args.remaining
            or args.annual
            or args.monthly
            or args.submap
            or args.csv
        ):
            parser.error(
                "Historical maps cannot be combined "
                "with travel reports."
            )

    return args

def main():
    args = parse_args()

    path = args.map
    scale = args.scale

    points_gdf = PointsLoader(path).load()

    if args.submap:
        try:
            points_gdf = filter_submap(
                points_gdf,
                args.submap,
            )

        except ValueError as error:
            raise SystemExit(str(error)) from error

    if args.annual or args.monthly:
        frequency = "M" if args.monthly else "Y"

        if args.cumulative:
            report = cumulative_progress(
                points_gdf,
                frequency,
            )

        else:
            report = new_destinations(
                points_gdf,
                frequency,
            ).to_frame()

        if args.chart and not report.empty:
            title = (
                f"{path.upper()} "
                f"{args.submap or ''} — Travel completion"
            )

            save_chart(
                report,
                args.chart,
                title,
            )

        if args.csv:
            export_csv(
                report.reset_index(),
                args.csv,
            )

        if report.empty:
            print("No recorded visits.")

        else:
            print(report.to_string())

        return

    if args.stats:
        print_completion(points_gdf, path)
        return

    if args.remaining:
        remaining = remaining_destinations(points_gdf)

        if args.csv:
            export_csv(remaining, args.csv)

        if remaining.empty:
            print("No remaining destinations.")

        else:
            print(remaining.to_string(index=False))

        return

    if args.stats or args.submap or args.csv:

        if args.csv:
            report = regional_completion(points_gdf)

            export_csv(
                report.reset_index(),
                args.csv,
            )

        print_completion(points_gdf, path)

        return

    generate_png = args.output in ("png", "both")
    generate_gif = args.output in ("gif", "both")

    meta_data = MetaLoader(path).load()

    submaps = meta_data["Submaps"]
    expansions = meta_data["Expansions"]

    if args.year is not None:
        points_gdf = annual_destinations(
            points_gdf,
            args.year,
        )

    # Create a sorted values df
    points_sorted = points_gdf.sort_values('date')

    # Generate plots
    plot_manager = PlotManager(
        points_gdf=points_gdf,
        submaps=submaps,
        expansions=expansions,
        #bgmaps=bgmaps,
        meta_data=meta_data,
        path=path,
        scale=scale
    )

    if args.year is not None:
        render_date = pd.Timestamp(
            year=args.year,
            month=12,
            day=31,
        )

        output_name = (
            f"{path}_{scale}_annual_{args.year}.png"
        )

        plot_manager.generate_plot(
            render_date,
            output_name=output_name,
        )

        return

    # Select unique visit dates
    visited = (
        points_sorted
        .dropna(subset=["date"])
        .drop_duplicates(subset=["date"])
    )

    if visited.empty:
        raise ValueError("No valid visit dates found.")

    first_date = visited["date"].min() - datetime.timedelta(days=1)
    last_date = visited["date"].max() + datetime.timedelta(days=1)

    gif = GifGenerator(
        input_folder="./plots/temp",
        output_gif=f"./gifs/{path}_{scale}.gif",
        duration=args.duration,
    )

    # Generate animated travel history
    if generate_gif:
        plot_manager.generate_plot(
            first_date,
            visited.iloc[0],
            copy=True,
        )

        for _, row in visited.iterrows():
            plot_manager.generate_plot(row["date"], row)

        plot_manager.generate_plot(
            last_date,
            visited.iloc[-1],
            copy=True,
        )

        gif.create_gif()

    # Generate final static map
    if generate_png and not generate_gif:
        plot_manager.generate_plot(
            last_date,
            visited.iloc[-1],
            copy=False,
        )

    # Remove temporary frames
    gif.cleanup_temp()

if __name__ == '__main__':
    main()
