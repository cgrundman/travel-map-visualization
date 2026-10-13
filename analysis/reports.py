from analysis.travel_stats import (
    cumulative_progress,
    export_csv,
    filter_submap,
    new_destinations,
    print_completion,
    regional_completion,
    remaining_destinations,
)
from plotting.travel_charts import save_chart


def handle_reports(points, args) -> bool:
    """Process requested travel reports."""

    if not any([
        args.stats,
        args.remaining,
        args.annual,
        args.monthly,
        args.submap,
        args.csv,
        args.chart,
        args.cumulative,
    ]):
        return False

    if args.submap:
        try:
            points = filter_submap(
                points,
                args.submap,
            )
        except ValueError as error:
            raise SystemExit(str(error)) from error

    if args.annual or args.monthly:
        time_report(points, args)

    elif args.remaining:
        remaining_report(points, args)

    else:
        completion_report(points, args)

    return True


def time_report(points, args):
    """Display annual or monthly statistics."""

    frequency = "M" if args.monthly else "Y"

    if args.cumulative:
        report = cumulative_progress(
            points,
            frequency,
        )
    else:
        report = new_destinations(
            points,
            frequency,
        ).to_frame()

    if args.chart and not report.empty:
        title = (
            f"{args.map.upper()} "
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


def remaining_report(points, args):
    """Display unvisited destinations."""

    report = remaining_destinations(points)

    if args.csv:
        export_csv(report, args.csv)

    if report.empty:
        print("No remaining destinations.")
    else:
        print(report.to_string(index=False))


def completion_report(points, args):
    """Display regional travel completion."""

    if args.csv:
        report = regional_completion(points)

        export_csv(
            report.reset_index(),
            args.csv,
        )

    print_completion(points, args.map)