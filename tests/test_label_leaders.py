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
