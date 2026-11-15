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
