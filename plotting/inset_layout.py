"""Align finished inset frames without changing their geographic scale."""

from matplotlib.transforms import Bbox


def align_inset_rows(fig, main_ax, named_axes, config):
    """Use measured, aspect-corrected frames, not their nominal anchor boxes."""
    fig.draw_without_rendering()
    main = main_ax.get_position()
    w, h = fig.get_size_inches() * 72
    gap = config.get("Gap Points", 4)
    margin = config.get("Margin Points", 3)
    left = main.x0 + margin / w

    def place_row(names, edge, top):
        x = left
        heights = []
        for name in names:
            if name not in named_axes:
                continue
            ax = named_axes[name]
            frame = ax.get_position()
            y = edge - frame.height if top else edge
            # The original locator would undo a position change on the next draw.
            ax.set_axes_locator(None)
            ax.set_position(Bbox.from_bounds(x, y, frame.width, frame.height))
            x += frame.width + gap / w
            heights.append(frame.height)
        return max(heights, default=0)

    edge = main.y1 - margin / h
    for row in config.get("Top Rows", []):
        edge -= place_row(row, edge, top=True) + gap / h
    place_row(config.get("Bottom Row", []), main.y0 + margin / h, top=False)

    for name in config.get("Anchored Left", []):
        if name not in named_axes:
            continue

        ax = named_axes[name]
        frame = ax.get_position()

        ax.set_axes_locator(None)
        ax.set_position(Bbox.from_bounds(
            left,
            frame.y0,
            frame.width,
            frame.height,
        ))
