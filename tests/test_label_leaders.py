from shapely.geometry import LineString, box

from plotting.label_grid import Box
from plotting.label_leaders import leader_distance, route_leader


def test_direct_leader_ends_at_label_edge():
    target = Box(20, 10, 30, 20)
    route = route_leader((10, 15), target, [], [], Box(0, 0, 40, 40))
    assert route == ((10, 15), (20, 15))
    assert leader_distance((10, 15), target) == 10


def test_route_avoids_other_label():
    obstacle = Box(13, 14, 17, 16)
    route = route_leader((10, 15), Box(20, 10, 30, 20),
                         [obstacle], [], Box(0, 0, 40, 40))
    assert route is not None
    assert not LineString(route).intersects(box(13, 14, 17, 16))


def test_blocked_leader_is_omitted():
    assert route_leader((10, 15), Box(20, 10, 30, 20),
                        [Box(12, 0, 18, 40)], [], Box(0, 0, 40, 40)) is None


def test_leader_cannot_cross_existing_leader():
    assert route_leader((10, 15), Box(20, 10, 30, 20), [],
                        [LineString([(15, 0), (15, 40)])], Box(0, 0, 40, 40)) is None


def test_anchor_inside_label_needs_no_line():
    assert route_leader((25, 15), Box(20, 10, 30, 20), [], [],
                        Box(0, 0, 40, 40)) is None


def test_offset_marker_survives_blocked_route_and_direct_label_has_no_marker():
    import matplotlib.pyplot as plt
    from plotting.label_layout import Label, layout_labels

    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    try:
        ax.set(xlim=(0, 10), ylim=(0, 10))
        # A decorative text obstacle blocks every direct or short elbow path.
        ax.text(5, 5, "BLOCK", fontsize=100, ha="center", va="center", rotation=90)
        displaced = ax.text(8, 5, "Offset", fontsize=6, ha="center", va="center")
        direct = ax.text(2, 8, "Direct", fontsize=6, ha="center", va="center")
        report = layout_labels(fig, [Label(displaced, 2, 5, True), Label(direct, 2, 8, True)],
                               [], (0, 0, 1, 1), {"Connect Offset Labels": True, "Leader Threshold": .75},
                               automatic=False)
        assert report["leaders_suppressed"] == 1
        assert report["offset_markers"] == 1
        assert len(ax.lines) == 1
        assert tuple(ax.lines[0].get_xydata()[0]) == (2, 5)
    finally:
        plt.close(fig)


def test_short_offset_draws_matching_line_and_marker():
    import matplotlib.pyplot as plt
    from plotting.label_layout import Label, layout_labels

    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    try:
        ax.set(xlim=(0, 10), ylim=(0, 10))
        label = ax.text(5.5, 5, "A", fontsize=6, ha="center", va="center")
        report = layout_labels(fig, [Label(label, 5, 5)], [], (0, 0, 1, 1),
                               {"Connect Offset Labels": True, "Leader Threshold": .75})
        assert report["leader_lines"] == report["offset_markers"] == 1
        assert tuple(ax.lines[1].get_xydata()[0]) == (5, 5)
        assert ax.lines[0].get_color() == ax.lines[1].get_color()
    finally:
        plt.close(fig)


def test_two_elbow_route_can_go_around_wide_obstacle():
    target = Box(30, 10, 38, 20)
    obstacle = Box(14, 7, 24, 23)
    bounds = Box(0, 0, 45, 37)
    assert route_leader((5, 15), target, [obstacle], [], bounds) is None
    route = route_leader((5, 15), target, [obstacle], [], bounds, allow_detours=True)
    assert route is not None
    assert len(route) == 4
    assert not LineString(route).intersects(box(14, 7, 24, 23))
