import io

import matplotlib.pyplot as plt
import pytest
from matplotlib.backends.backend_svg import FigureCanvasSVG
from PIL import Image, ImageChops

from plotting.png_export import crop_box, save_cropped_png


@pytest.mark.parametrize("dpi", [100, 375])
def test_raw_png_matches_previous_export(tmp_path, dpi):
    fig, ax = plt.subplots(figsize=(3.13, 2.71), dpi=dpi)
    try:
        fig.patch.set_facecolor("#c7c0a3")
        ax.plot([0, 1], [1, 0], color="red", alpha=.7)
        ax.text(.3, .4, "Travel map", fontsize=9)
        cropping = (.11, .13, .92, .83)
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png")
        buffer.seek(0)
        path = tmp_path / "direct.png"
        save_cropped_png(fig, path, cropping)
        with Image.open(buffer) as old, Image.open(path) as new:
            expected = old.crop(crop_box(*old.size, cropping))
            assert new.mode == expected.mode == "RGBA"
            assert new.size == expected.size
            assert ImageChops.difference(expected, new).getbbox(alpha_only=False) is None
    finally:
        plt.close(fig)


def test_export_restores_non_agg_canvas(tmp_path):
    fig, ax = plt.subplots()
    try:
        canvas = FigureCanvasSVG(fig)
        save_cropped_png(fig, tmp_path / "test.png", (0, 0, 1, 1))
        assert fig.canvas is canvas
        with Image.open(tmp_path / "test.png") as image:
            assert image.size == (640, 480)
    finally:
        plt.close(fig)
