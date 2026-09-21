import argparse
import datetime

import pandas as pd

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

    return parser.parse_args()

def main():
    args = parse_args()
    path = args.map
    scale = args.scale

    # Load the JSON Meta-Data, Points data, and map data
    meta_data = MetaLoader(path).load()
    points_gdf = PointsLoader(path).load()
    submaps = meta_data["Submaps"]
    expansions = meta_data["Expansions"]
    #bgmaps = sorted({
    #    f.stem
    #    for f in Path(path+"/bg_maps/").iterdir()
    #    if f.is_file()
    #})
    #bgmaps = meta_data["Background Maps"]

    # Create a sorted values df
    points_sorted = points_gdf.sort_values('date')

    # Generate plots
    old_date = None
    plot_manager = PlotManager(
        points_gdf=points_gdf,
        submaps=submaps,
        expansions=expansions,
        #bgmaps=bgmaps,
        meta_data=meta_data,
        path=path,
        scale=scale
    )

    # Create gif from produced plots
    gif = GifGenerator(
        input_folder="./plots/temp",
        output_gif=f"./gifs/{path}_{1}.gif",
        duration=200
    )

    current_date = points_sorted['date'].min() - datetime.timedelta(days=1)

    if small_gif:
        # Add first plot
        plot_manager.generate_plot(current_date, points_sorted.iloc[0], copy=True)

    # Plot all dates
    for _, row in points_sorted.iterrows():
        current_date = row['date']
        if pd.notna(current_date) and current_date != old_date:
            if small_gif:
                plot_manager.generate_plot(current_date, row)
            old_date = current_date

    # Create Last Plot
    old_date += datetime.timedelta(days=1)

    if small_gif:
        plot_manager.generate_plot(old_date, row, copy=True)

        # Generate GIF
        gif.create_gif()

    elif small_map:
        plot_manager.generate_plot(old_date, row, copy=False)


    # Large Plot
    if large_map:
        plot_manager = PlotManager(
            points_gdf=points_gdf,
            submaps=submaps,
            expansions=expansions,
            #bgmaps=bgmaps,
            meta_data=meta_data,
            path=path,
            scale=5
        )

        plot_manager.generate_plot(old_date, row, copy=False)

    # File Cleanup
    gif.cleanup_temp()

if __name__ == '__main__':
    main()
