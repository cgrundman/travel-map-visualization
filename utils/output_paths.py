from pathlib import Path


def build_output_path(
    args,
    extension: str,
) -> Path:
    """Build the destination path for a map."""

    if extension not in ("png", "mp4"):
        raise ValueError(
            f"Unsupported output format: {extension}"
        )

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