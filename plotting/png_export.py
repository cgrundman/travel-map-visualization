"""Export the cropped Agg raster without encoding an intermediate PNG."""

from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image


def crop_box(width, height, cropping):
    left, top, right, bottom = cropping
    return (round(width * left), round(height * top),
            round(width * right), round(height * bottom))


def save_cropped_png(fig, output_path, cropping):
    """Draw once, crop the raw RGBA buffer, and encode the final image once.

    Use a temporary Agg canvas if the figure is hosted by a non-Agg backend;
    preserve the original canvas and the existing crop rounding convention.
    Pillow's default PNG compression is unchanged.
    """
    output_path = Path(output_path)
    original_canvas = fig.canvas
    canvas = original_canvas if isinstance(original_canvas, FigureCanvasAgg) else FigureCanvasAgg(fig)
    try:
        canvas.draw()
        pixels = canvas.buffer_rgba()
        height, width, _ = pixels.shape
        with Image.frombuffer("RGBA", (width, height), pixels, "raw", "RGBA", 0, 1) as image:  # noqa: SIM117
            with image.crop(crop_box(width, height, cropping)) as cropped:
                cropped.save(output_path, format="PNG")
    finally:
        if canvas is not original_canvas:
            fig.set_canvas(original_canvas)
