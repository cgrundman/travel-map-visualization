"""Smoke tests using real map assets and PNG output, without GUI."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image
import pytest

from data.points_loader import PointsLoader
from main import parse_args
from metadata.meta_loader import MetaLoader
from plotting.render import render_maps


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.render
@pytest.mark.parametrize("code", ["de", "eu", "us", "ir"])
@pytest.mark.parametrize("mode", ["standard", "historical", "annual", "trip"])
def test_render_real_map(code, mode, monkeypatch, tmp_path):
    monkeypatch.chdir(ROOT)
    # GeoPandas requests an idle draw after each layer. In headless tests
    # defer these redundant intermediate draws; savefig still draws the
    # complete figure using the real renderer and real geographic assets.
    monkeypatch.setattr(FigureCanvasAgg, "draw_idle", lambda self: None)
    points = PointsLoader(code).load()
    last_visit = points["date"].max()
    day = last_visit.date().isoformat()
    period_args = {
        "standard": [],
        "historical": ["--date", day],
        "annual": ["--year", str(last_visit.year)],
        "trip": ["--from", day, "--to", day, "--title", "Test trip"],
    }[mode]
    name = f"{code}_{mode}"
    args = parse_args([
        "-m", code, "-s", "1", "--output-dir", str(tmp_path),
        "--name", name, *period_args,
    ])

    figures_before = plt.get_fignums()
    try:
        render_maps(points, args)
        path = tmp_path / f"{name}.png"
        assert path.is_file() and path.stat().st_size > 0
        meta = MetaLoader(code).load()["Plotting"]
        width, height = (round(value * 100) for value in meta["Figure Size"])
        left, top, right, bottom = meta["Cropping"]
        expected = (
            round(width * right) - round(width * left),
            round(height * bottom) - round(height * top),
        )
        with Image.open(path) as image:
            assert image.format == "PNG"
            assert image.size == expected
            image.load()
            # Catch empty/solid-color renders without brittle pixel snapshots.
            assert len(image.convert("RGB").resize((64, 64)).getcolors(4096)) > 20
        assert plt.get_fignums() == figures_before
    finally:
        for figure in set(plt.get_fignums()) - set(figures_before):
            plt.close(figure)


@pytest.mark.render
def test_render_named_trip(monkeypatch, tmp_path):
    """Render a saved trip using the real entry point and map assets."""
    import json
    import sys

    from main import main

    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(FigureCanvasAgg, "draw_idle", lambda self: None)
    preset = tmp_path / "trips.json"
    preset.write_text(json.dumps({
        "weekend": {
            "title": "Test named trip",
            "map": "de",
            "start": "2026-11-21",
            "end": "2026-11-22",
            "scale": 1,
            "color_mode": "binary",
        }
    }), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "main.py", "--trip", "weekend", "--trip-file", str(preset),
        "--output-dir", str(tmp_path),
    ])

    figures_before = plt.get_fignums()
    try:
        main()
        output = tmp_path / "weekend.png"
        assert output.is_file()
        with Image.open(output) as image:
            assert image.format == "PNG"
            image.load()
            assert len(image.convert("RGB").resize((64, 64)).getcolors(4096)) > 20
        assert plt.get_fignums() == figures_before
    finally:
        for figure in set(plt.get_fignums()) - set(figures_before):
            plt.close(figure)


@pytest.mark.render
def test_render_trip_batch(monkeypatch, tmp_path):
    """Render two saved trips on different maps into distinct PNG files."""
    import json
    import sys

    from main import main

    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(FigureCanvasAgg, "draw_idle", lambda self: None)
    preset = tmp_path / "trips.json"
    preset.write_text(json.dumps({
        "first": {
            "title": "First trip", "map": "de",
            "start": "2026-11-21", "end": "2026-11-22",
        },
        "second": {
            "title": "Second trip", "map": "us",
            "start": "2021-07-26", "end": "2021-07-26",
        },
    }), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "main.py", "--all-trips", "--trip-file", str(preset),
        "-s", "1", "--output-dir", str(tmp_path),
    ])

    figures_before = plt.get_fignums()
    try:
        main()
        assert {path.name for path in tmp_path.glob("*.png")} == {
            "first.png", "second.png"
        }
        for path in tmp_path.glob("*.png"):
            with Image.open(path) as image:
                assert image.format == "PNG"
                image.load()
                assert len(image.convert("RGB").resize((64, 64)).getcolors(4096)) > 20
        assert plt.get_fignums() == figures_before
    finally:
        for figure in set(plt.get_fignums()) - set(figures_before):
            plt.close(figure)
