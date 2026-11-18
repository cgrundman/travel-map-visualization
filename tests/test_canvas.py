from unittest.mock import Mock

import pytest
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from plotting.canvas import defer_canvas_draws


def test_defer_draws_restores_canvas_and_allows_explicit_draw():
    canvas = FigureCanvasAgg(Figure())
    canvas.draw = Mock()
    original = canvas.draw_idle
    with defer_canvas_draws(canvas):
        canvas.draw_idle()
        canvas.draw.assert_not_called()
        canvas.draw()
        canvas.draw.assert_called_once()
    assert canvas.draw_idle == original
    canvas.draw_idle()
    assert canvas.draw.call_count == 2


def test_restores_override_on_error():
    canvas = FigureCanvasAgg(Figure())
    original = Mock()
    canvas.draw_idle = original
    with pytest.raises(RuntimeError):
        with defer_canvas_draws(canvas):
            raise RuntimeError("test")
    assert canvas.draw_idle is original
