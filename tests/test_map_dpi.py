from pathlib import Path

import pytest

from main import parse_args
from metadata.meta_loader import MetaLoader
from plotting.resolution import required_dpi, resolve_png_dpi
from utils.output_paths import build_output_path


def test_map_specific_dpi():
    root = Path(__file__).resolve().parents[1]
    de = MetaLoader(str(root / "de")).load()
    eu = MetaLoader(str(root / "eu")).load()
    assert required_dpi(eu) > required_dpi(de) >= 300
    assert required_dpi(eu) <= 600
    args = parse_args(["-m", "eu"])
    assert resolve_png_dpi(eu, args) == required_dpi(eu)
    assert resolve_png_dpi(eu, parse_args(["--preview"])) == 100
    assert resolve_png_dpi(eu, parse_args(["-s", "5"])) == 500
    assert resolve_png_dpi(eu, parse_args(["--dpi", "375"])) == 375


@pytest.mark.parametrize("argv", [
    ["--dpi", "50"], ["--dpi", "601"], ["--dpi", "400", "-s", "3"],
    ["--dpi", "400", "--preview"], ["--dpi", "400", "-o", "mp4"],
    ["--dpi", "400", "--stats"],
])
def test_invalid_dpi(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_dpi_filename():
    args = parse_args(["-m", "eu", "--dpi", "375"])
    assert build_output_path(args, "png") == Path("plots/eu_375dpi.png")


@pytest.mark.parametrize("code, expected", [("de", 375), ("eu", 500), ("us", 600), ("ir", 550)])
def test_final_map_label_configuration(code, expected):
    root = Path(__file__).resolve().parents[1]
    metadata = MetaLoader(str(root / code)).load()
    assert metadata["Labels"]["Grid"]["Enabled"] is True
    assert metadata["Labels"]["Grid"]["Glyph Height Ratio"] > 0
    assert required_dpi(metadata) == expected


def test_smallest_inset_controls_dpi_and_cap():
    from plotting.resolution import dpi_details
    meta = {"Labels": {"Typography": {"Font Size": 6}},
            "Expansions": [{"Labels": {"Typography": {"Font Size": 2}}}]}
    details = dpi_details(meta)
    assert details["dpi"] == 600
    assert details["uncapped_dpi"] > 600
    assert details["achieved_pixels"] < details["target_pixels"]


def test_europe_microstate_insets_preserve_font_size_and_dpi():
    from plotting.typography import effective_typography, expansion_labels
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "eu")).load()
    base = effective_typography(meta["Labels"])["Font Size"]
    for expansion in meta["Expansions"]:
        if expansion["Text"] in ("LUXEMBOURG", "VATICAN CITY"):
            assert expansion["height/width"] == ["9.5%", "9.5%"]
            assert effective_typography(expansion_labels(meta["Labels"], expansion))["Font Size"] == pytest.approx(base)
    assert required_dpi(meta) == 500


def test_alpine_inset_preserves_european_destination_typography():
    from plotting.typography import effective_typography, expansion_labels
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "eu")).load()
    swiss = next(e for e in meta["Expansions"] if e["Text"] == "SWITZERLAND")
    height, width = swiss["height/width"]
    assert height == width  # Proportional resizing is a cartographic choice.
    assert effective_typography(expansion_labels(meta["Labels"], swiss))["Font Size"] == pytest.approx(
        effective_typography(meta["Labels"])["Font Size"])
    assert required_dpi(meta) == 500


def test_german_inset_titles_have_contrast_outline():
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "de")).load()
    assert all(e.get("outline", 0) > 0 for e in meta["Expansions"])
    assert required_dpi(meta) == 375


def test_us_inset_grid_and_title_contrast():
    from plotting.typography import effective_typography, expansion_labels
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "us")).load()
    dc = next(e for e in meta["Expansions"] if e["Text"] == "Washington DC")
    assert effective_typography(expansion_labels(meta["Labels"], dc))["Font Size"] == pytest.approx(
        effective_typography(meta["Labels"])["Font Size"])
    assert meta["Labels"]["Grid"]["Cell Height"] * meta["Labels"]["Grid"]["Glyph Height Ratio"] == pytest.approx(2.8)
    assert dc["Labels"]["Grid"]["Maximum Displacement"] > meta["Labels"]["Grid"]["Maximum Displacement"]
    assert all(e.get("outline", 0) > 0 for e in meta["Expansions"])
    assert required_dpi(meta) == 600


def test_tehran_inset_enlarges_destination_font():
    from plotting.typography import effective_typography, expansion_labels
    root = Path(__file__).resolve().parents[1]
    meta = MetaLoader(str(root / "ir")).load()
    tehran = next(e for e in meta["Expansions"] if "Labels" in e)
    base_size = effective_typography(meta["Labels"])["Font Size"]
    assert effective_typography(expansion_labels(meta["Labels"], tehran))["Font Size"] == pytest.approx(1.25 * base_size)
    assert required_dpi(meta) == 550
