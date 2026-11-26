"""Deterministic nearest-free placement using measured text footprints."""

from dataclasses import dataclass
from math import hypot

from matplotlib.patches import Rectangle

from plotting.label_grid import Box, OccupancyGrid, measure_text, visible_axes_bounds


@dataclass
class Label:
    artist: object
    longitude: float
    latitude: float
    locked: bool = False


def candidate_offsets(cell_width, cell_height, maximum):
    """Grid translations ordered by distance, then stable direction."""
    offsets = [(0, 0)]
    for x in range(-int(maximum / cell_width), int(maximum / cell_width) + 1):
        for y in range(-int(maximum / cell_height), int(maximum / cell_height) + 1):
            dx, dy = x * cell_width, y * cell_height
            if (dx or dy) and hypot(dx, dy) <= maximum:
                offsets.append((dx, dy))
    return sorted(offsets, key=lambda offset: (
        hypot(*offset), abs(offset[1]), -offset[1], offset[0]
    ))


def place_boxes(grid, boxes, locked, maximum, automatic=True):
    """Reserve locked and conflict-free originals first, then move conflicts.

    A failed label keeps its preferred position and is reported as unresolved.
    """
    offsets = candidate_offsets(grid.cell_width, grid.cell_height, maximum)
    result = {}
    pending = []
    for index in sorted(locked):
        box = boxes[index]
        result[index] = (0, 0, grid.conflicts(box))
        grid.reserve(box)
    for index, box in enumerate(boxes):
        if index in locked:
            continue
        if not grid.conflicts(box):
            result[index] = (0, 0, False)
            grid.reserve(box)
        else:
            pending.append(index)
    for index in pending:
        box = boxes[index]
        for dx, dy in offsets[1:] if automatic else ():
            target = box.translated(dx, dy)
            if not grid.conflicts(target):
                result[index] = (dx, dy, False)
                grid.reserve(target)
                break
        else:
            result[index] = (0, 0, True)
            grid.reserve(box)
    return [result[i] for i in range(len(boxes))]


def _diagnostic_box(ax, box, color):
    fig = ax.figure
    w, h = fig.get_size_inches() * 72
    ax.add_patch(Rectangle(
        (box.left / w, box.bottom / h),
        (box.right - box.left) / w, (box.top - box.bottom) / h,
        transform=fig.transFigure, fill=False, edgecolor=color,
        linewidth=.45, zorder=200, clip_on=False,
    ))


def layout_labels(fig, labels, markers, cropping, settings, automatic=True, debug=False):
    """Resolve labels after all axis limits and inset positions are finalized."""
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    dpi = fig.dpi
    width = settings.get("Cell Width", 4)
    height = settings.get("Cell Height", 8)
    maximum = settings.get("Maximum Displacement", 24)
    padding = settings.get("Padding", 1)
    leader = settings.get("Leader Threshold", 10)
    report = {"placed": 0, "moved": 0, "unresolved": []}

    for ax in fig.axes:
        candidates = [label for label in labels if label.artist.axes is ax]
        if not candidates:
            continue
        bounds = visible_axes_bounds(ax, cropping)
        if bounds is None:
            continue
        grid = OccupancyGrid(bounds, width, height)
        artists = {label.artist for label in candidates}

        # Reserve regional titles, water labels and other decorative text.
        for text in ax.texts:
            if text not in artists and text.get_visible() and text.get_text():
                grid.reserve(measure_text(text, renderer, dpi, padding=padding))
        # Main map labels must not lie under any inset.
        if ax is fig.axes[0]:
            for inset in fig.axes[1:]:
                grid.reserve(Box.from_display(inset.bbox, dpi).padded(padding))
        for artist in ax.artists:
            if artist.get_visible():
                grid.reserve(Box.from_display(artist.get_window_extent(renderer), dpi))
        # Protect visible destination markers (size in typographic points).
        for marker_ax, lon, lat, radius in markers:
            if marker_ax is ax:
                x, y = ax.transData.transform((lon, lat)) * 72 / dpi
                grid.reserve(Box(x-radius, y-radius, x+radius, y+radius).padded(padding))

        boxes = [measure_text(label.artist, renderer, dpi, padding,
                              settings.get("Outline Width", 0))
                 for label in candidates]
        placements = place_boxes(grid, boxes,
                                 {i for i, label in enumerate(candidates) if label.locked},
                                 maximum, automatic=automatic)
        for label, box, (dx, dy, unresolved) in zip(candidates, boxes, placements):
            artist = label.artist
            report["placed"] += 1
            if unresolved:
                report["unresolved"].append(artist.get_text())
            if dx or dy:
                preferred = ax.transData.transform(artist.get_position())
                shifted = preferred + [dx * dpi / 72, dy * dpi / 72]
                position = ax.transData.inverted().transform(shifted)
                artist.set_position(position)
                report["moved"] += 1
                if hypot(dx, dy) >= leader:
                    ax.annotate("", xy=(label.longitude, label.latitude), xytext=position,
                                arrowprops={"arrowstyle": "-", "color": artist.get_color(),
                                            "linewidth": .45, "alpha": .65,
                                            "shrinkA": 4, "shrinkB": 1},
                                zorder=artist.get_zorder()-1, annotation_clip=True)
            if debug:
                _diagnostic_box(ax, box.translated(dx, dy),
                                "#d02020" if unresolved else "#189748" if dx or dy else "#2377bf")
    return report
