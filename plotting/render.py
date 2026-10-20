import datetime

import pandas as pd

from analysis.map_filters import annual_destinations
from metadata.meta_loader import MetaLoader
from plotting.gif_generator import GifGenerator
from plotting.plotting_manager import PlotManager
from utils.file_utils import ensure_directory_exists


def render_maps(points_gdf, args):
    """Generate the requested travel maps."""

    path = args.map
    scale = args.scale

    ensure_directory_exists("plots/temp")
    ensure_directory_exists("plots")
    ensure_directory_exists("gifs")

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

    if args.date:
        render_date = pd.Timestamp(args.date)

        output_name = (
            f"{path}_{scale}_"
            f"{args.date.isoformat()}.png"
        )

        plot_manager.generate_plot(
            render_date,
            output_name=output_name,
        )

        return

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