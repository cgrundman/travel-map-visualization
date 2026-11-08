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
        "plots" if extension == "png" else "videos"
    )

    directory = (
        args.output_dir
        if args.output_dir is not None
        else Path(default_dir)
    )

    if args.name:
        stem = args.name

    else:
        stem = f"{args.map}_{args.scale}"

        if args.date:
            stem += f"_{args.date.isoformat()}"

        elif args.year is not None:
            stem += f"_annual_{args.year}"

    return Path(directory) / f"{stem}.{extension}"