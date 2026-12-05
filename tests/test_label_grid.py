import matplotlib.pyplot as plt
import pytest

from plotting.label_grid import Box, OccupancyGrid, measure_text, visible_axes_bounds


def test_grid_exact_intersection_and_boundaries():
    grid = OccupancyGrid(Box(0, 0, 40, 40), 10, 10)
    grid.reserve(Box(1, 1, 5, 5))
    assert grid.conflicts(Box(4, 4, 6, 6))
    assert not grid.conflicts(Box(5, 5, 7, 7))
    assert grid.conflicts(Box(-1, 0, 2, 2))
    assert list(grid.cells(Box(0, 0, 20, 10))) == [(0, 0), (1, 0)]


def test_clips_protected_obstacles():
    grid = OccupancyGrid(Box(0, 0, 20, 20), 5, 5)
    grid.reserve(Box(-100, -100, 4, 4))
    assert grid.conflicts(Box(1, 1, 3, 3))
    assert not grid.conflicts(Box(6, 6, 9, 9))
    assert list(grid.occupied_cells()) == [Box(0, 0, 5, 5)]


@pytest.mark.parametrize("dpi", [100, 300, 500])
def test_actual_text_width_and_padding(dpi):
    fig, ax = plt.subplots(dpi=dpi)
    try:
        narrow = ax.text(.5, .5, "iii", fontsize=8)
        wide = ax.text(.5, .5, "WWW", fontsize=8)
        fig.draw_without_rendering()
        renderer = fig.canvas.get_renderer()
        a = measure_text(narrow, renderer, dpi, padding=0)
        b = measure_text(wide, renderer, dpi, padding=0)
        assert b.right - b.left > a.right - a.left
        assert measure_text(narrow, renderer, dpi, padding=1, outline_width=2) == a.padded(2)
        assert visible_axes_bounds(ax, (0, 0, 1, 1)).contains(a)
    finally:
        plt.close(fig)


def test_nearest_placement_keeps_originals():
    from plotting.label_layout import place_boxes

    grid = OccupancyGrid(Box(0, 0, 100, 100), 4, 8)
    original = [Box(20, 20, 30, 25), Box(22, 21, 32, 26), Box(32, 20, 42, 25)]
    result = place_boxes(grid, original, set(), 16)
    assert result[0] == result[2] == (0, 0, False)
    assert result[1][:2] != (0, 0)
    assert result[1][2] is False


def test_locked_and_unresolved():
    from plotting.label_layout import place_boxes

    grid = OccupancyGrid(Box(0, 0, 10, 10), 4, 8)
    box = Box(1, 1, 9, 9)
    result = place_boxes(grid, [box, box], {1}, 4)
    assert result == [(0, 0, True), (0, 0, False)]


def test_real_axes_moves_only_conflict():
    from plotting.label_layout import Label, layout_labels

    fig, ax = plt.subplots(dpi=100)
    try:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        a = ax.text(5, 5, "Quedlinburg", ha="center", va="center")
        b = ax.text(5, 5, "Falkenstein", ha="center", va="center")
        c = ax.text(8, 8, "Berlin", ha="center", va="center")
        report = layout_labels(fig, [Label(a, 5, 5, True), Label(b, 5, 5),
                                     Label(c, 8, 8)], [], (0, 0, 1, 1),
                               {"Maximum Displacement": 40})
        assert report["moved"] == 1
        assert report["unresolved"] == []
        assert a.get_position() == (5, 5)
        assert c.get_position() == (8, 8)
        assert tuple(b.get_position()) != (5, 5)
    finally:
        plt.close(fig)


def test_final_conflicts_counts_both_labels_and_obstacles():
    from plotting.label_layout import final_conflicts
    boxes = [Box(0, 0, 5, 5), Box(4, 4, 6, 6), Box(20, 20, 25, 25)]
    assert final_conflicts(boxes, [False, False, True]) == (1, {0, 1, 2})


def test_grid_copy_is_independent():
    grid = OccupancyGrid(Box(0, 0, 30, 30), 5, 5)
    grid.reserve(Box(0, 0, 3, 3))
    clone = grid.copy()
    clone.reserve(Box(1, 1, 5, 5))
    assert clone.conflicts(Box(4, 4, 5, 5))
    assert not grid.conflicts(Box(4, 4, 5, 5))
