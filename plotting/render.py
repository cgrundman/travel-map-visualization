from argparse import Namespace
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from analysis.map_filters import date_range_destinations
from analysis.periods import selected_period
from metadata.meta_loader import MetaLoader
from plotting.assets import AssetCache
from plotting.destinations import resolve_label_mode
from plotting.plotting_manager import PlotManager
from plotting.resolution import dpi_details, resolve_png_dpi, resolve_web_dpi, web_dpi_details
from plotting.video_generator import VideoGenerator, require_ffmpeg
from utils.output_paths import build_output_path


def render_maps(points_gdf, args):
    """Generate one or more travel maps."""

    assets = AssetCache()
    for request in expand_render_requests(args):
        if request.year is not None:
            print(f"Generating map for {request.year}")

        render_single_map(
            points_gdf,
            request,
            assets=assets,
        )


def render_single_map(points_gdf, args, assets=None, metadata=None):
    """Render an individual map request."""

    if args.output in ("mp4", "both"):
        require_ffmpeg()

    args = Namespace(**vars(args))
    meta_data = MetaLoader(args.map).load() if metadata is None else metadata
    if args.output in ("png", "both"):
        web = getattr(args, "web", False)
        explicit_dpi = getattr(args, "dpi", None) is not None
        args.dpi = resolve_web_dpi(meta_data, args) if web else resolve_png_dpi(meta_data, args)
        print(f"{'WebP' if web else 'PNG'} resolution: {args.dpi} DPI")
        if (web and not explicit_dpi) or (getattr(args, "auto_dpi", False) and not getattr(args, "preview", False)):
            details = web_dpi_details(meta_data) if web else dpi_details(meta_data)
            if details["uncapped_dpi"] > details["dpi"]:
                print(f"DPI cap: smallest glyph reaches {details['achieved_pixels']:.1f} px "
                      f"of {details['target_pixels']} px target.")
    else:
        args.dpi = 100 * args.scale

    period = selected_period(args)
    if period is not None:
        points_gdf = date_range_destinations(points_gdf, period.start, period.end)
        meta_data = deepcopy(meta_data)
        for label in meta_data["Text"]:
            if label["type"] == "Subtitle":
                label["text"] = period.subtitle
            if label["type"] == "Title" and getattr(args, "title", None):
                label["text"] = args.title
        if args.color_mode in (None, "binary") and getattr(args, "labels", None) in (None, "period", "all"):
            for label in meta_data.get("Annual Review", {}).get("Key Text", []):
                if period.kind != "year":
                    label["text"] = label["text"].replace("this year", "this period")
                meta_data["Text"].append(label)

    manager = PlotManager(
        points_gdf=points_gdf,
        submaps=meta_data["Submaps"],
        expansions=meta_data["Expansions"],
        meta_data=meta_data,
        path=args.map,
        scale=args.scale,
        annual=period is not None,
        color_mode=args.color_mode,
        assets=assets,
        label_mode=getattr(args, "labels", None),
        empty_as_unvisited=bool(getattr(args, "category", None)),
        label_placement=getattr(args, "label_placement", None),
        label_debug=getattr(args, "label_debug", False),
        dpi=args.dpi,
        profile=getattr(args, "profile_render", False),
    )

    if args.output in ("png", "both"):
        render_static(
            manager,
            points_gdf,
            args,
        )

    if args.output in ("mp4", "both"):
        manager.destination_renderer.label_mode = resolve_label_mode(
            getattr(args, "labels", None), animation=True
        )
        video_args = Namespace(**vars(args))
        video_args.scale = getattr(args, "video_scale", args.scale)
        manager.plot_scale = video_args.scale
        manager.dpi = 100 * video_args.scale
        manager.destination_renderer.scale = video_args.scale
        render_animation(
            manager,
            points_gdf,
            video_args,
        )


    return manager.label_report


def render_static(manager, points, args):
    """Generate a single static travel map."""

    period = selected_period(args)
    if args.date:
        render_date = pd.Timestamp(args.date)
    elif period is not None:
        render_date = pd.Timestamp(period.end)
    else:
        last_visit = points["date"].max()

        if pd.isna(last_visit):
            # A category may contain only unvisited destinations.
            if not getattr(args, "category", None):
                raise ValueError("No valid visit dates found.")
            render_date = pd.Timestamp.today().normalize()
        else:
            render_date = last_visit + pd.Timedelta(days=1)

    output_path = build_output_path(args, "webp" if getattr(args, "web", False) else "png")

    manager.generate_plot(
        render_date,
        output_path,
    )

    print(f"Map saved to {output_path}")


def render_animation(manager, points, args):
    """Generate an animated travel history."""

    visited = (
        points
        .dropna(subset=["date"])
        .sort_values("date")
        .drop_duplicates(subset=["date"])
    )

    if visited.empty:
        raise ValueError("No valid visit dates found.")

    first_date = (
        visited["date"].min()
        - pd.Timedelta(days=1)
    )

    last_date = (
        visited["date"].max()
        + pd.Timedelta(days=1)
    )

    output_path = build_output_path(args, "mp4")

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with TemporaryDirectory() as temp_dir:
        folder = Path(temp_dir)

        manager.generate_plot(
            first_date,
            folder / "000000.png",
        )

        for index, (_, row) in enumerate(
            visited.iterrows(),
            start=1,
        ):
            manager.generate_plot(
                row["date"],
                folder / f"{index:06d}.png",
                row=row,
            )

        manager.generate_plot(
            last_date,
            folder / f"{len(visited) + 1:06d}.png",
        )

        video = VideoGenerator(
            input_folder=str(folder),
            output_video=str(output_path),
            duration=args.duration,
            fps=args.fps,
            quality=18 if args.quality is None else args.quality,
        )

        video.create_video()

    print(f"Video saved to {output_path}")

def expand_render_requests(args):
    """Expand annual batches into individual requests."""

    if not args.years:
        yield args
        return

    start, end = args.years

    for year in range(start, end + 1):
        request = Namespace(**vars(args))

        request.year = year
        request.years = None

        if args.name:
            request.name = f"{args.name}_{year}"

        yield request