import argparse
import datetime
from pathlib import Path

from analysis.reports import handle_reports
from analysis.periods import parse_month
from analysis.trip_reports import ordered_trips, print_trip_catalog, print_trip_summary
from data.categories import CATEGORY_CODES, filter_categories
from data.points_loader import PointsLoader
from data.trips_loader import DEFAULT_TRIP_FILE, MAP_CODES, get_trip, load_trips
from plotting.regions import COLOR_MODES
from plotting.destinations import LABEL_MODES
from plotting.render import render_maps


def apply_trip_config(args, trip):
    """Apply a saved trip, keeping explicit CLI rendering overrides."""
    args.trip = trip.key
    args.auto_dpi = args.scale is None and not trip.scale_explicit and not args.preview and args.dpi is None
    if args.preview:
        args.scale = 1
    args.start_date = trip.start
    args.end_date = trip.end
    for field in ("map", "scale", "color_mode", "title"):
        if getattr(args, field) is None:
            setattr(args, field, getattr(trip, field))
    if args.name is None and not getattr(args, "web", False):
        args.name = trip.key


def require_only_options(parser, args, allowed, mode):
    """Reject options that would otherwise be silently ignored in a mode."""
    defaults = vars(parser.parse_args([]))
    aliases = {"start_date": "from", "end_date": "to"}
    invalid = [
        "--" + aliases.get(field, field.replace("_", "-"))
        for field, value in vars(args).items()
        if field not in allowed and value != defaults[field]
    ]
    if invalid:
        parser.error(f"{mode} cannot be combined with {', '.join(invalid)}.")


def parse_args(argv=None):
    """Parse command-line arguments for map generation."""

    parser = argparse.ArgumentParser(
        description="Generate personalized travel maps."
    )

    parser.add_argument(
        "--map",
        "-m",
        type=str.lower,
        choices=MAP_CODES,
        help="Select the map to generate (default: eu).",
    )

    parser.add_argument(
        "--scale",
        "-s",
        type=int,
        choices=range(1, 6),
        help="Set rendering scale from 1 to 5 (default: automatic PNG DPI, MP4 1).",
    )

    parser.add_argument("--dpi", type=int, choices=range(100, 601), metavar="100-600",
                        help="Override automatic static PNG DPI (100–600).")

    parser.add_argument(
        "--preview", action="store_true",
        help="Render a scale-1 PNG in previews/ instead of plots/.",
    )

    parser.add_argument(
        "--web", action="store_true",
        help="Export optimized WebP maps or MP4 video into the website asset tree.",
    )

    parser.add_argument(
        "--color-mode",
        choices=COLOR_MODES,
        default=None,
        help="Control regional and flag coloration.",
    )

    parser.add_argument(
        "--labels", choices=LABEL_MODES,
        help="Destination labels: none, active day, selected period, or all visited.",
    )

    parser.add_argument("--label-placement", choices=("manual", "grid"),
                        help="Override the map label placement strategy.")
    parser.add_argument("--clean-outputs", action="store_true",
                        help="List obsolete local output files (dry run).")
    parser.add_argument("--cleanup-scope", choices=("obsolete", "previews"),
                        help="Select known obsolete files or all preview/calibration outputs.")
    parser.add_argument("--delete-outputs", action="store_true",
                        help="Actually delete the files selected by --clean-outputs.")

    parser.add_argument("--profile-render", action="store_true",
                        help="Print layer, layout and PNG export timing.")
    parser.add_argument("--calibrate-expansion", type=int, metavar="INDEX",
                        help="Calibrate a single expansion (zero-based metadata index).")
    parser.add_argument("--calibrate-labels", action="store_true",
                        help="Compare annual label grid/font configurations in local previews.")

    parser.add_argument("--label-debug", action="store_true",
                        help="Draw measured label footprints in PNG output.")

    parser.add_argument(
        "--output",
        "-o",
        type=str.lower,
        choices=["png", "mp4", "both"],
        default="png",
        help="Select output format (default: png).",
    )

    parser.add_argument(
        "--duration",
        "-d",
        type=int,
        default=200,
        help="Video frame duration in milliseconds (default: 200).",
    )

    parser.add_argument(
        "--fps",
        type=int,
        help="MP4 output frames per second (default: native frame rate).",
    )

    parser.add_argument(
        "--quality",
        type=int,
        help="H.264 CRF quality, 0 to 51 (default: 18, lower is higher quality).",
    )

    parser.add_argument(
        "--category", choices=CATEGORY_CODES, action="append", type=str.lower,
        help="Limit maps and reports to a category (repeat for multiple categories).",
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

    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Custom directory for generated maps.",
    )

    parser.add_argument(
        "--name",
        type=str,
        help="Custom output filename without extension.",
    )

    map_period = parser.add_mutually_exclusive_group()

    map_period.add_argument(
        "--date",
        type=datetime.date.fromisoformat,
        help="Render a map as of YYYY-MM-DD.",
    )

    map_period.add_argument(
        "--day", type=datetime.date.fromisoformat,
        help="Highlight first visits on YYYY-MM-DD (rather than an as-of snapshot).",
    )

    map_period.add_argument(
        "--month", type=parse_month, metavar="YYYY-MM",
        help="Highlight first visits in a calendar month.",
    )

    map_period.add_argument(
        "--year",
        type=int,
        help="Render destinations first visited in a year.",
    )

    map_period.add_argument(
        "--years",
        nargs=2,
        type=int,
        metavar=("START", "END"),
        help="Generate annual maps for an inclusive year range.",
    )

    trip_mode = parser.add_mutually_exclusive_group()

    trip_mode.add_argument(
        "--trip",
        help="Render a named trip from trips.json.",
    )

    trip_mode.add_argument(
        "--list-trips",
        action="store_true",
        help="List saved trips without rendering a map.",
    )

    trip_mode.add_argument(
        "--all-trips",
        action="store_true",
        help="Render all saved trip maps.",
    )

    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show first-visit statistics for a named trip, without rendering.",
    )

    parser.add_argument(
        "--trip-file",
        type=Path,
        help="Alternative JSON trip configuration file.",
    )

    parser.add_argument(
        "--from", dest="start_date", type=datetime.date.fromisoformat,
        help="First day of an inclusive trip date range.",
    )
    parser.add_argument(
        "--to", dest="end_date", type=datetime.date.fromisoformat,
        help="Last day of an inclusive trip date range.",
    )
    parser.add_argument(
        "--title",
        help="Optional custom title for a date-range map.",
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

    args = parser.parse_args(argv)

    if args.clean_outputs:
        require_only_options(parser, args, {"clean_outputs", "cleanup_scope", "delete_outputs"}, "--clean-outputs")
        return args
    if args.cleanup_scope is not None or args.delete_outputs:
        parser.error("--cleanup-scope and --delete-outputs require --clean-outputs.")

    if args.calibrate_expansion is not None and (not args.calibrate_labels or args.calibrate_expansion < 0):
        parser.error("--calibrate-expansion requires --calibrate-labels and a nonnegative index.")
    if args.calibrate_labels:
        require_only_options(parser, args, {"map", "year", "calibrate_labels", "calibrate_expansion", "output_dir", "category", "profile_render"},
                             "--calibrate-labels")
        if args.year is None:
            parser.error("--calibrate-labels requires --year.")

    if args.dpi is not None and (args.scale is not None or args.preview or args.output == "mp4"):
        parser.error("--dpi applies to PNG output and cannot be combined with --scale or --preview.")

    if args.profile_render and (args.output != "png" or any((args.stats, args.remaining, args.annual, args.monthly, args.csv, args.chart, args.submap, args.cumulative))):
        parser.error("--profile-render requires PNG map rendering.")

    if args.label_debug and args.output != "png":
        parser.error("--label-debug requires PNG output.")

    if args.preview and (args.scale is not None or args.output != "png"):
        parser.error("--preview requires PNG output and cannot be combined with --scale.")

    if args.web and (args.preview or args.label_debug or (args.scale is not None and args.output != "mp4")):
        parser.error("--web cannot be combined with --preview, --label-debug or static --scale; use --dpi for WebP.")
    if args.web and args.category:
        parser.error("--web currently requires the unfiltered destination catalog.")
    if args.web and any((args.stats, args.remaining, args.annual, args.monthly, args.csv, args.chart, args.submap, args.cumulative)):
        parser.error("--web applies to map rendering only.")

    if args.trip_file is not None and not (
        args.trip is not None or args.list_trips or args.all_trips
    ):
        parser.error("--trip-file requires --trip, --list-trips or --all-trips.")

    if args.summary and args.trip is None:
        parser.error("--summary requires --trip.")

    if args.list_trips or args.all_trips:
        allowed = {"trip_file", "list_trips"} if args.list_trips else {
            "trip_file", "all_trips", "scale", "color_mode", "output_dir", "labels", "preview", "category", "label_placement", "label_debug", "dpi", "profile_render", "web"
        }
        mode = "--list-trips" if args.list_trips else "--all-trips"
        require_only_options(parser, args, allowed, mode)
        try:
            args.trip_catalog = load_trips(args.trip_file or DEFAULT_TRIP_FILE)
        except ValueError as exc:
            parser.error(str(exc))
        return args

    if args.summary:
        require_only_options(
            parser, args, {"trip", "trip_file", "summary", "map", "csv", "category"},
            "--summary",
        )
        if args.csv and args.csv.resolve() == (args.trip_file or DEFAULT_TRIP_FILE).resolve():
            parser.error("Choose a CSV output path different from the trip configuration file.")

    if args.trip is not None:
        if any(value is not None for value in (
            args.start_date, args.end_date, args.date, args.day, args.month, args.year, args.years
        )):
            parser.error("--trip cannot be combined with --from, --to, --date, --day, --month, --year or --years.")

        try:
            trip = get_trip(args.trip, args.trip_file or DEFAULT_TRIP_FILE)
        except ValueError as exc:
            parser.error(str(exc))

        apply_trip_config(args, trip)

        if args.summary:
            return args

    # Preserve the existing defaults for commands without a trip preset.
    if args.map is None:
        args.map = "eu"
    if not hasattr(args, "auto_dpi"):
        args.auto_dpi = args.scale is None and args.dpi is None and not args.preview
    args.video_scale = args.scale if args.scale is not None else 1
    if args.scale is None:
        args.scale = 1 if args.preview or args.output == "mp4" else 3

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

    if args.fps is not None or args.quality is not None:
        if args.output not in ("mp4", "both"):
            parser.error("--fps and --quality require MP4 output.")

    if args.fps is not None:
        if not 1 <= args.fps <= 120:
            parser.error("FPS must be between 1 and 120.")
        if args.fps * args.duration < 1000:
            parser.error("FPS must preserve every visit frame. Increase FPS or duration.")

    if args.quality is not None and not 0 <= args.quality <= 51:
        parser.error("Quality must be between 0 and 51.")

    if args.years:
        start, end = args.years

        if start > end:
            parser.error(
                "Start year must not exceed end year."
            )

        if not 1678 <= start <= end <= 2261:
            parser.error(
                "Years must be between 1678 and 2261."
            )

    for period_date in (args.day, args.month):
        if period_date is not None and not 1678 <= period_date.year <= 2261:
            parser.error("Calendar periods must be between 1678 and 2261.")

    if args.year is not None and not 1678 <= args.year <= 2261:
        parser.error("Year must be between 1678 and 2261.")

    if (args.start_date is None) != (args.end_date is None):
        parser.error("--from and --to must be provided together.")

    if args.start_date is not None:
        if args.start_date > args.end_date:
            parser.error("Start date must not exceed end date.")
        if not (
            datetime.date(1678, 1, 1) <= args.start_date <= args.end_date
            <= datetime.date(2261, 12, 31)
        ):
            parser.error("Trip dates must be between 1678 and 2261.")
        if args.date or args.day or args.month or args.year is not None or args.years:
            parser.error("Trip ranges cannot be combined with calendar selections.")

    if args.title is not None and (
        args.start_date is None or not args.title.strip()
    ):
        parser.error("--title requires a date range and a non-empty title.")

    if args.date or args.day or args.month or args.year is not None or args.years or args.start_date is not None:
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

    if args.name is not None and (
        not args.name.strip()
        or args.name in (".", "..")
        or "/" in args.name
        or "\\" in args.name
        or args.name.lower().endswith((".png", ".gif", ".mp4", ".webp"))
    ):
        parser.error(
            "Provide a filename without a directory "
            "or image extension."
        )

    if (args.output_dir or args.name) and (
        args.stats
        or args.remaining
        or args.annual
        or args.monthly
        or args.submap
        or args.csv
        or args.chart
    ):
        parser.error(
            "--output-dir and --name apply to maps only."
        )

    if args.labels == "period" and not (
        args.day or args.month or args.year is not None or args.years or args.start_date is not None
    ):
        parser.error("--labels period requires a calendar or trip map.")

    if (args.preview or args.dpi is not None) and any((args.stats, args.remaining, args.annual,
            args.monthly, args.submap, args.csv, args.chart)):
        parser.error("--preview and --dpi apply to map rendering only.")

    if (args.labels is not None or args.label_placement is not None or args.label_debug) and any((args.stats, args.remaining, args.annual,
            args.monthly, args.submap, args.csv, args.chart)):
        parser.error("--labels applies to map rendering only.")

    if args.color_mode and (
        args.stats
        or args.remaining
        or args.annual
        or args.monthly
        or args.submap
        or args.csv
        or args.chart
    ):
        parser.error(
            "--color-mode applies to map rendering only."
        )

    return args

def render_trip_batch(args):
    """Render every saved trip with an independent request and filename."""
    if not args.trip_catalog:
        print("No saved trips.")
        return

    points_by_map = {}
    for trip in ordered_trips(args.trip_catalog):
        request = argparse.Namespace(**vars(args))
        request.all_trips = False
        apply_trip_config(request, trip)
        if request.map not in points_by_map:
            points_by_map[request.map] = filter_categories(
                PointsLoader(request.map).load(), request.category
            )
        if request.category and points_by_map[request.map].empty:
            print(f"Skipping {trip.key}: no destinations match the selected categories.")
            continue
        print(f"Generating trip {trip.key}: {trip.title}")
        render_maps(points_by_map[request.map], request)


def main():
    """Run the travel map application."""

    args = parse_args()

    if args.clean_outputs:
        import subprocess
        from utils.output_cleanup import clean_outputs
        try:
            clean_outputs(scope=args.cleanup_scope or "obsolete", delete=args.delete_outputs)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            raise SystemExit(f"Cleanup stopped: {exc}") from exc
        return

    if args.list_trips:
        print_trip_catalog(args.trip_catalog)
        return

    if args.all_trips:
        render_trip_batch(args)
        return

    points_gdf = filter_categories(PointsLoader(args.map).load(), args.category)

    if args.summary:
        print_trip_summary(points_gdf, args)
        return

    if handle_reports(points_gdf, args):
        return

    if args.category and points_gdf.empty:
        raise SystemExit("No destinations match the selected categories.")

    if args.calibrate_labels:
        from plotting.calibration import calibrate_labels
        calibrate_labels(points_gdf, args)
        return

    render_maps(points_gdf, args)


if __name__ == "__main__":
    main()
