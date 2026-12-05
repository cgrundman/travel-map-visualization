import pytest

from plotting.resolution import required_dpi
from plotting.typography import effective_typography, glyph_height_points


def test_legacy_typography_is_unchanged():
    labels = {"Typography": {"Font Size": 6}, "Grid": {"Cell Height": 5}}
    assert effective_typography(labels) == {"Font Size": 6}


@pytest.mark.parametrize("height,ratio", [(4, .7), (6, .8), (8, .9)])
def test_derived_glyph_height(height, ratio):
    labels = {"Typography": {"Font Size": 99}, "Grid": {"Cell Height": height, "Glyph Height Ratio": ratio}}
    assert glyph_height_points(effective_typography(labels), "Hg") == pytest.approx(height * ratio)
    assert labels["Typography"]["Font Size"] == 99


def test_smaller_grid_needs_higher_dpi():
    metadata = {"Labels": {"Grid": {"Cell Height": 6, "Glyph Height Ratio": .8}}}
    large = required_dpi(metadata)
    metadata["Labels"]["Grid"]["Cell Height"] = 4
    assert required_dpi(metadata) > large


def test_expansion_inherits_and_overrides_grid_typography():
    from plotting.typography import expansion_labels
    base = {"Grid": {"Cell Height": 6, "Cell Width": 3, "Glyph Height Ratio": .8},
            "Typography": {"Font Size": 5.5, "Font Color": "red"}}
    local = expansion_labels(base, {"Labels": {"Grid": {"Cell Height": 4}}})
    assert local["Grid"]["Cell Width"] == 3
    assert glyph_height_points(effective_typography(local), "Hg") == pytest.approx(3.2)
    assert base["Grid"]["Cell Height"] == 6
    explicit = expansion_labels(base, {"Labels": {"Typography": {"Font Size": 4}}})
    assert effective_typography(explicit)["Font Size"] == 4
