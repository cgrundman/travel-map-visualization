from pathlib import Path

from analysis.periods import selected_period

WEB_ROOT = Path("web_exports")


def web_asset_path(map_code, kind, key):
    """Canonical publication path relative to the web asset root."""
    base = Path(map_code)
    if kind in ("day", "month", "year"):
        return base / "calendar" / kind / f"{key}.webp"
    if kind == "trip":
        return base / "trips" / f"{key}.webp"
    if kind == "range":
        return base / "ranges" / f"{key}.webp"
    if kind == "as-of":
        return base / "as-of" / f"{key}.webp"
    if kind == "animation":
        return base / "animation" / "history.mp4"
    if kind == "overview":
        return base / "overview.webp"
    raise ValueError(f"Unsupported web asset kind: {kind}")


def build_output_path(
    args,
    extension: str,
) -> Path:
    """Build the destination path for a map."""

    if extension not in ("png", "mp4", "webp"):
        raise ValueError(
            f"Unsupported output format: {extension}"
        )

    if extension == "webp" or getattr(args, "web", False):
        root = args.output_dir or WEB_ROOT
        if args.name:
            return Path(root) / f"{args.name}.{extension}"
        if extension == "mp4":
            return Path(root) / web_asset_path(args.map, "animation", "history")
        period = selected_period(args)
        if period is not None:
            return Path(root) / web_asset_path(args.map, period.kind, period.key)
        if args.date:
            return Path(root) / web_asset_path(args.map, "as-of", args.date.isoformat())
        return Path(root) / web_asset_path(args.map, "overview", "overview")

    default_dir = (
        ("previews" if getattr(args, "preview", False) else "plots")
        if extension == "png" else "videos"
    )

    directory = (
        args.output_dir
        if args.output_dir is not None
        else Path(default_dir)
    )

    if args.name:
        stem = args.name

    else:
        dpi = getattr(args, "dpi", None) if extension == "png" else None
        suffix = args.scale if dpi is None else dpi // 100 if dpi % 100 == 0 else f"{dpi}dpi"
        stem = f"{args.map}_{suffix}"

        if args.date:
            stem += f"_{args.date.isoformat()}"

        elif getattr(args, "day", None) is not None:
            stem += f"_day_{args.day.isoformat()}"

        elif getattr(args, "month", None) is not None:
            stem += f"_month_{args.month.isoformat()[:7]}"

        elif args.year is not None:
            stem += f"_annual_{args.year}"

        elif args.start_date is not None:
            stem += f"_{args.start_date.isoformat()}_to_{args.end_date.isoformat()}"

    return Path(directory) / f"{stem}.{extension}"