from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from PIL import Image, ImageChops

from main import parse_args
from metadata.meta_loader import MetaLoader
from plotting.png_export import save_cropped_raster
from plotting.resolution import required_dpi, resolve_web_dpi
from utils.output_paths import build_output_path


@pytest.mark.parametrize("argv, extension, expected", [
    (["--year", "2026"], "webp", "eu/calendar/year/2026.webp"),
    (["--month", "2026-12"], "webp", "eu/calendar/month/2026-12.webp"),
    (["--day", "2026-12-24"], "webp", "eu/calendar/day/2026-12-24.webp"),
    (["--date", "2026-12-24"], "webp", "eu/as-of/2026-12-24.webp"),
    ([], "webp", "eu/overview.webp"),
    (["-o", "mp4"], "mp4", "eu/animation/history.mp4"),
    (["--from", "2026-12-24", "--to", "2026-12-25"], "webp",
     "eu/ranges/2026-12-24_to_2026-12-25.webp"),
])
def test_web_paths(argv, extension, expected, tmp_path):
    args = parse_args(["--web", *argv, "--output-dir", str(tmp_path)])
    assert build_output_path(args, extension) == tmp_path / expected


def test_named_trip_default_web_path(tmp_path):
    trips = tmp_path / "trips.json"
    trips.write_text('{"weekend":{"title":"Weekend","map":"de","start":"2026-12-24","end":"2026-12-25"}}')
    args = parse_args(["--web", "--trip", "weekend", "--trip-file", str(trips)])
    assert build_output_path(args, "webp") == Path("web_exports/de/trips/weekend.webp")


@pytest.mark.parametrize("argv", [
    ["--preview"], ["--scale", "2"], ["--label-debug"], ["--stats"],
    ["--name", "map.webp"], ["--calibrate-labels", "--year", "2026"],
])
def test_incompatible_web_options(argv):
    with pytest.raises(SystemExit):
        parse_args(["--web", *argv])


@pytest.mark.parametrize("code", ["eu", "de", "us", "ir"])
def test_web_dpi_is_map_specific_and_lower_than_publication(code):
    root = Path(__file__).resolve().parents[1]
    metadata = MetaLoader(str(root / code)).load()
    dpi = resolve_web_dpi(metadata, parse_args(["--web"]))
    assert 150 <= dpi <= 450
    assert dpi < required_dpi(metadata)
    assert resolve_web_dpi(metadata, parse_args(["--web", "--dpi", "225"])) == 225


def test_lossless_webp_matches_png_pixels(tmp_path):
    fig, ax = plt.subplots(figsize=(3.13, 2.71), dpi=100)
    try:
        fig.patch.set_facecolor("#3b3a38")
        ax.text(.3, .4, "Travel map", color="#f0e5cc")
        ax.plot([0, 1], [1, 0], color="red")
        cropping = (.11, .13, .92, .83)
        png = tmp_path / "map.png"
        webp = tmp_path / "map.webp"
        save_cropped_raster(fig, png, cropping)
        save_cropped_raster(fig, webp, cropping)
        with Image.open(png) as first, Image.open(webp) as second:
            assert second.format == "WEBP"
            assert first.size == second.size
            assert ImageChops.difference(first.convert("RGBA"), second.convert("RGBA")).getbbox(alpha_only=False) is None
    finally:
        plt.close(fig)
