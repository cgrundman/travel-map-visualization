"""Defer redundant interactive redraws while building a static figure."""

from contextlib import contextmanager


@contextmanager
def defer_canvas_draws(canvas):
    """Suppress draw_idle requests; explicit draw/savefig still work."""
    original = canvas.__dict__.get("draw_idle")
    had_override = "draw_idle" in canvas.__dict__
    canvas.draw_idle = lambda *args, **kwargs: None
    try:
        yield
    finally:
        if had_override:
            canvas.draw_idle = original
        else:
            del canvas.draw_idle
