"""Deterministic nearest-free placement using measured text footprints."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import hypot

from matplotlib.patches import Rectangle
from shapely.geometry import LineString, box as rectangle

from plotting.label_leaders import leader_distance, route_leader

from plotting.label_grid import Box, OccupancyGrid, measure_text, visible_axes_bounds


@dataclass
class Label:
    artist: object
    longitude: float
    latitude: float
    locked: bool = False


@lru_cache(maxsize=64)
def candidate_offsets(cell_width, cell_height, maximum):
    """Grid translations ordered by distance, then stable direction."""
    offsets = [(0, 0)]
    for x in range(-int(maximum / cell_width), int(maximum / cell_width) + 1):
        for y in range(-int(maximum / cell_height), int(maximum / cell_height) + 1):
            dx, dy = x * cell_width, y * cell_height
            if (dx or dy) and hypot(dx, dy) <= maximum:
                offsets.append((dx, dy))
    return tuple(sorted(offsets, key=lambda offset: (
        hypot(*offset), abs(offset[1]), -offset[1], offset[0]
    )))


def place_boxes(grid, boxes, locked, maximum, automatic=True, anchor_boxes=None):
    """Reserve locked and conflict-free originals first, then move conflicts.

    A failed label keeps its preferred position and is reported as unresolved.
    """
    offsets = candidate_offsets(grid.cell_width, grid.cell_height, maximum)

    def conflicts(box, index):
        return grid.conflicts(box) or any(
            box.intersects(other) for j, other in enumerate(anchor_boxes or [])
            if j != index and other != anchor_boxes[index]
        )

    result = {}
    pending = []
    for index in sorted(locked):
        box = boxes[index]
        result[index] = (0, 0, conflicts(box, index))
        grid.reserve(box)
    for index, box in enumerate(boxes):
        if index in locked:
            continue
        if not conflicts(box, index):
            result[index] = (0, 0, False)
            grid.reserve(box)
        else:
            pending.append(index)
    for index in pending:
        box = boxes[index]
        for dx, dy in offsets[1:] if automatic else ():
            target = box.translated(dx, dy)
            if not conflicts(target, index):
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


def final_conflicts(boxes, obstacle_flags):
    """Count final overlapping pairs and all affected labels (not only failed placements)."""
    affected = {i for i, flag in enumerate(obstacle_flags) if flag}
    pairs = 0
    for (i, a), (j, b) in combinations(enumerate(boxes), 2):
        if a.intersects(b):
            pairs += 1
            affected.update((i, j))
    return pairs, affected


def layout_labels(fig, labels, markers, cropping, settings, automatic=True, debug=False, axis_settings=None):
    """Resolve labels after all axis limits and inset positions are finalized."""
    fig.draw_without_rendering()
    renderer = fig.canvas.get_renderer()
    dpi = fig.dpi
    report = {"placed": 0, "moved": 0, "unresolved": [], "overlap_pairs": 0,
              "conflicting_labels": 0, "obstacle_conflicts": 0, "leader_lines": 0, "leaders_suppressed": 0, "suppressed_leader_labels": [], "offset_markers": 0,
              "total_displacement_pt": 0.0, "max_displacement_pt": 0.0, "axes": []}

    for ax in fig.axes:
        local = (axis_settings or {}).get(ax, settings)
        width = local.get("Cell Width", 4)
        height = local.get("Cell Height", 8)
        maximum = local.get("Maximum Displacement", 24)
        padding = local.get("Padding", 1)
        leader = local.get("Leader Threshold", 10)
        connect = local.get("Connect Offset Labels", False)
        candidates = [label for label in labels if label.artist.axes is ax]
        if not candidates:
            continue
        bounds = visible_axes_bounds(ax, cropping)
        if bounds is None:
            report["placed"] += len(candidates)
            report["unresolved"].extend(label.artist.get_text() for label in candidates)
            report["conflicting_labels"] += len(candidates)
            report["obstacle_conflicts"] += len(candidates)
            continue
        visible_bounds = bounds
        clearance = local.get("Edge Clearance", 0)
        if clearance and bounds.right - bounds.left > 2 * clearance and bounds.top - bounds.bottom > 2 * clearance:
            bounds = bounds.padded(-clearance)
        grid = OccupancyGrid(bounds, width, height)
        artists = {label.artist for label in candidates}

        protected = []
        # Reserve regional titles, water labels and other decorative text.
        for text in ax.texts:
            if text not in artists and text.get_visible() and text.get_text():
                obstacle = measure_text(text, renderer, dpi, padding=padding)
                protected.append(obstacle)
                grid.reserve(obstacle)
        # Main map labels must not lie under any inset.
        if ax is fig.axes[0]:
            for inset in fig.axes[1:]:
                obstacle = Box.from_display(inset.bbox, dpi).padded(padding)
                protected.append(obstacle)
                grid.reserve(obstacle)
        for artist in ax.artists:
            if artist.get_visible():
                obstacle = Box.from_display(artist.get_window_extent(renderer), dpi)
                protected.append(obstacle)
                grid.reserve(obstacle)
        # Protect visible destination markers (size in typographic points).
        for marker_ax, lon, lat, radius in markers:
            if marker_ax is ax:
                x, y = ax.transData.transform((lon, lat)) * 72 / dpi
                grid.reserve(Box(x-radius, y-radius, x+radius, y+radius).padded(padding))

        boxes = [measure_text(label.artist, renderer, dpi, padding,
                              local.get("Outline Width", 0))
                 for label in candidates]
        anchors = [tuple(ax.transData.transform((label.longitude, label.latitude)) * 72 / dpi)
                   for label in candidates]
        anchor_boxes = [Box(x-1, y-1, x+1, y+1) for x, y in anchors] if connect else None
        # Keep the obstacle index intact for final collision auditing.
        placements = place_boxes(grid.copy(), boxes,
                                 {i for i, label in enumerate(candidates) if label.locked},
                                 maximum, automatic=automatic, anchor_boxes=anchor_boxes)
        final = [box.translated(dx, dy) for box, (dx, dy, _) in zip(boxes, placements)]
        # Route against the completed label layout. Where a pointer is blocked,
        # try nearby free cells before giving up, without altering locked labels.
        requests = [(leader_distance(anchor, final[i]), i, anchor)
                    for i, anchor in enumerate(anchors)
                    if leader_distance(anchor, final[i]) >= leader]
        drawn = []
        routes = {}
        for _, i, anchor in sorted(requests):
            label = candidates[i]
            obstacles = protected + [box for j, box in enumerate(final) if j != i]
            route_bounds = visible_bounds.padded(-.6) if connect and clearance else bounds
            if not route_bounds.contains(Box(*anchor, *anchor)):
                route_bounds = visible_bounds
            route = route_leader(anchor, final[i], obstacles, drawn, route_bounds, allow_detours=connect)
            if connect and route is None and automatic and not label.locked:
                for dx, dy in candidate_offsets(width, height, maximum):
                    target = boxes[i].translated(dx, dy)
                    if target == final[i] or grid.conflicts(target):
                        continue
                    if any(target.intersects(other) for j, other in enumerate(final) if j != i):
                        continue
                    if any(target.intersects(other) for j, other in enumerate(anchor_boxes)
                           if j != i and other != anchor_boxes[i]):
                        continue
                    region = rectangle(target.left, target.bottom, target.right, target.top)
                    if any(line.intersects(region) for line in drawn):
                        continue
                    distance = leader_distance(anchor, target)
                    candidate_route = None if distance < leader else route_leader(
                        anchor, target, obstacles, drawn, route_bounds, allow_detours=connect)
                    if distance < leader or candidate_route is not None:
                        final[i] = target
                        placements[i] = (dx, dy, False)
                        route = candidate_route
                        break
            if route is not None:
                routes[i] = route
                drawn.append(LineString(route))

        blocked = [grid.conflicts(box) or any(box.intersects(other)
                   for j, other in enumerate(anchor_boxes or [])
                   if j != i and other != anchor_boxes[i]) for i, box in enumerate(final)]
        pair_count, affected = final_conflicts(final, blocked)
        report["overlap_pairs"] += pair_count
        report["conflicting_labels"] += len(affected)
        report["obstacle_conflicts"] += sum(blocked)
        report["axes"].append({"axis": fig.axes.index(ax), "labels": len(candidates),
                               "conflicting_labels": len(affected), "overlap_pairs": pair_count})
        for i, (label, box, (dx, dy, unresolved)) in enumerate(zip(candidates, boxes, placements)):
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
                distance = hypot(dx, dy)
                report["total_displacement_pt"] += distance
                report["max_displacement_pt"] = max(report["max_displacement_pt"], distance)

            if debug:
                _diagnostic_box(ax, final[i],
                                "#d02020" if i in affected else "#189748" if dx or dy else "#2377bf")

            if leader_distance(anchors[i], final[i]) < leader:
                continue
            route = routes.get(i)
            if route is None:
                report["leaders_suppressed"] += 1
                report["suppressed_leader_labels"].append(artist.get_text())
            else:
                coords = ax.transData.inverted().transform(
                    [(x * dpi / 72, y * dpi / 72) for x, y in route])
                ax.plot(coords[:, 0], coords[:, 1], color=artist.get_color(),
                        linewidth=.55 if connect else .4, alpha=.9 if connect else .72,
                        zorder=artist.get_zorder()-1, solid_capstyle="round",
                        scalex=False, scaley=False)
                report["leader_lines"] += 1
            # A displaced name retains its geographic marker even if no safe path
            # can be found; a name directly on its destination needs no marker.
            if route is not None or (connect and visible_bounds.contains(Box(*anchors[i], *anchors[i]))):
                ax.plot(label.longitude, label.latitude, marker="o", markersize=2 if connect else 1.6,
                        color=artist.get_color(), markeredgewidth=0, linestyle="none",
                        zorder=artist.get_zorder()-1, scalex=False, scaley=False)
                report["offset_markers"] += 1
    report["mean_displacement_pt"] = report["total_displacement_pt"] / max(report["placed"], 1)
    return report
