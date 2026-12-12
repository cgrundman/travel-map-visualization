COLOR_MODES = (
    "progressive",
    "binary",
    "full",
)


def resolve_color_mode(mode, annual=False):
    """Select the regional coloration mode."""

    if mode is None:
        return "binary" if annual else "progressive"

    if mode not in COLOR_MODES:
        raise ValueError(f"Unknown color mode: {mode}")

    return mode


def calculate_regional_ratios(
    points,
    submaps,
    current_date,
    mode="progressive",
    empty_as_unvisited=False,
    annual_history=False,
):
    """Calculate coloration ratios for all submaps."""

    mode = resolve_color_mode(mode)

    ratios = {}

    for submap in submaps:
        name = submap["Name"]

        if submap.get("Background", False):
            ratios[name] = 1.0
            continue

        region_points = points.loc[
            points["submap"] == name
        ]

        visited = (
            region_points["date"] <= current_date
        ).sum()

        if mode == "full":
            ratio = 1.0

        elif mode == "binary":
            ratio = float(visited > 0)
            if annual_history and not visited and "previously_visited" in region_points:  # noqa: SIM102
                if region_points["previously_visited"].any():
                    ratio = 0.35

        elif region_points.empty:
            ratio = 0.0 if empty_as_unvisited else 1.0

        else:
            ratio = visited / len(region_points)

        ratios[name] = ratio

    return ratios