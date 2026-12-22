"""Route short leader lines in physical points, clear of text and other lines."""

from math import hypot

from shapely.geometry import LineString
from shapely.geometry import box as rectangle


def nearest_point(point, box):
    x, y = point
    return (min(max(x, box.left), box.right),
            min(max(y, box.bottom), box.top))


def leader_distance(anchor, target):
    x, y = nearest_point(anchor, target)
    return hypot(x - anchor[0], y - anchor[1])


def route_leader(anchor, target, obstacles, existing, bounds, allow_detours=False):
    """Choose a direct or single-elbow route, or omit an ambiguous leader.

    All coordinates are physical typographic points. The end touches the
    padded label rectangle, not its glyphs. Obstacles include other labels.
    """
    distance = leader_distance(anchor, target)
    if not distance:
        return None
    x, y = anchor
    cx, cy = (target.left + target.right) / 2, (target.bottom + target.top) / 2
    ends = [nearest_point(anchor, target),
            (target.left, cy), (target.right, cy),
            (cx, target.top), (cx, target.bottom)]
    candidates = []
    for end in dict.fromkeys(ends):
        for route in ((anchor, end), (anchor, (x, end[1]), end),
                      (anchor, (end[0], y), end)):
            route = tuple(dict.fromkeys(route))
            if len(route) < 2:
                continue
            line = LineString(route)
            # Do not let a detour become an excessively long pointer.
            if line.length <= 1.6 * distance + 8:
                candidates.append((line.length + 2 * (len(route) - 2), route, line))
    # Allow touching the target edge, but never approaching through its text.
    target_inner = rectangle(target.left + .05, target.bottom + .05,
                             target.right - .05, target.top - .05)
    protected = [rectangle(o.left, o.bottom, o.right, o.top) for o in obstacles]
    extent = rectangle(bounds.left, bounds.bottom, bounds.right, bounds.top)
    def first_safe(options):
        for _, route, line in sorted(options, key=lambda item: (item[0], item[1])):
            if not extent.covers(line) or line.intersects(target_inner):
                continue
            if any(line.intersects(obstacle) for obstacle in protected):
                continue
            if any(line.intersects(prior) for prior in existing):
                continue
            return route
        return None

    direct = first_safe(candidates)
    if direct is not None or not allow_detours:
        return direct
    # A second elbow may be needed around tightly packed inset labels. Try
    # rails just beyond obstacle edges, never through an obstacle or the frame.
    rails_x = {bounds.left + .1, bounds.right - .1}
    rails_y = {bounds.bottom + .1, bounds.top - .1}
    for obstacle in obstacles:
        if leader_distance(anchor, obstacle) <= 1.6 * distance + 8:
            rails_x.update((obstacle.left - .25, obstacle.right + .25))
            rails_y.update((obstacle.bottom - .25, obstacle.top + .25))
    alternatives = []
    for end in dict.fromkeys(ends):
        routes = [((x, y), (rail, y), (rail, end[1]), end) for rail in sorted(rails_x)
                  if bounds.left <= rail <= bounds.right]
        routes.extend(((x, y), (x, rail), (end[0], rail), end) for rail in sorted(rails_y)
                      if bounds.bottom <= rail <= bounds.top)
        for route in routes:
            route = tuple(dict.fromkeys(route))
            if len(route) < 2:
                continue
            line = LineString(route)
            if line.length <= 1.6 * distance + 8:
                alternatives.append((line.length + 2 * (len(route) - 2), route, line))
    return first_safe(alternatives)
