"""Measure label footprints and index rectangle occupancy in typographic points."""

from dataclasses import dataclass
from math import ceil, floor



@dataclass(frozen=True)
class Box:
    left: float
    bottom: float
    right: float
    top: float

    @classmethod
    def from_display(cls, bbox, dpi):
        """Convert Matplotlib's display-pixel bounds into physical points."""
        return cls(*(value * 72 / dpi for value in bbox.extents))

    def padded(self, amount):
        return Box(self.left - amount, self.bottom - amount,
                   self.right + amount, self.top + amount)

    def translated(self, dx, dy):
        return Box(self.left + dx, self.bottom + dy,
                   self.right + dx, self.top + dy)

    def intersects(self, other):
        return (self.left < other.right and self.right > other.left
                and self.bottom < other.top and self.top > other.bottom)

    def contains(self, other):
        return (self.left <= other.left and self.bottom <= other.bottom
                and self.right >= other.right and self.top >= other.top)

    def intersection(self, other):
        result = Box(max(self.left, other.left), max(self.bottom, other.bottom),
                     min(self.right, other.right), min(self.top, other.top))
        return result if result.left < result.right and result.bottom < result.top else None


class OccupancyGrid:
    """A sparse spatial index: cells narrow candidates, exact boxes decide conflicts."""

    def __init__(self, bounds, cell_width=4, cell_height=8):
        if cell_width <= 0 or cell_height <= 0:
            raise ValueError("Grid cell dimensions must be positive.")
        self.bounds = bounds
        self.cell_width = cell_width
        self.cell_height = cell_height
        self._cells = {}

    def cells(self, box):
        clipped = self.bounds.intersection(box)
        if clipped is None:
            return
        x0 = floor((clipped.left - self.bounds.left) / self.cell_width)
        x1 = ceil((clipped.right - self.bounds.left) / self.cell_width)
        y0 = floor((clipped.bottom - self.bounds.bottom) / self.cell_height)
        y1 = ceil((clipped.top - self.bounds.bottom) / self.cell_height)
        for x in range(x0, x1):
            for y in range(y0, y1):
                yield x, y

    def reserve(self, box):
        for cell in self.cells(box):
            self._cells.setdefault(cell, set()).add(box)

    def conflicts(self, box):
        if not self.bounds.contains(box):
            return True
        return any(box.intersects(other)
                   for cell in self.cells(box)
                   for other in self._cells.get(cell, ()))

    def copy(self):
        clone = OccupancyGrid(self.bounds, self.cell_width, self.cell_height)
        clone._cells = {cell: boxes.copy() for cell, boxes in self._cells.items()}
        return clone

    def occupied_cells(self):
        for x, y in sorted(self._cells):
            left = self.bounds.left + x * self.cell_width
            bottom = self.bounds.bottom + y * self.cell_height
            yield Box(left, bottom, left + self.cell_width,
                      bottom + self.cell_height).intersection(self.bounds)


def measure_text(text, renderer, dpi, padding=1, outline_width=0):
    """Measure actual glyph/layout bounds including outline and clearance."""
    return Box.from_display(text.get_window_extent(renderer=renderer), dpi).padded(
        padding + outline_width / 2
    )


def visible_axes_bounds(ax, cropping):
    """Intersect the actual axes with the exported image's crop rectangle."""
    fig = ax.figure
    width, height = fig.get_size_inches() * 72
    left, top, right, bottom = cropping
    crop = Box(left * width, (1 - bottom) * height,
               right * width, (1 - top) * height)
    return Box.from_display(ax.bbox, fig.dpi).intersection(crop)
