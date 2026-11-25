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
