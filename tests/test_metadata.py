from pathlib import Path

import pytest

from data.points_loader import PointsLoader
from metadata.meta_loader import MetaLoader

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("code", ["de", "eu", "ir", "us"])
def test_map_metadata(code):
    """Validate map metadata and plotting configuration."""

    meta = MetaLoader(str(ROOT / code)).load()

    plot = meta["Plotting"]

    # Validate figure dimensions
    width, height = plot["Figure Size"]

    assert width > 0 and height > 0

    # Validate normalized cropping boundaries
    left, bottom, right, top = plot["Cropping"]

    assert 0 <= left < right <= 1
    assert 0 <= bottom < top <= 1

    # Validate plotting boundaries
    for axis in ("xlims", "ylims"):
        low, high = plot["Plotting Area"][axis]

        assert low < high

    # Validate unique submap identifiers
    names = [item["Name"] for item in meta["Submaps"]]

    assert names and len(names) == len(set(names))

    # Validate expansion configuration
    assert isinstance(meta["Expansions"], list)

@pytest.mark.parametrize("code", ["de", "eu", "ir", "us"])
def test_location_submap_consistency(code):
    """Ensure every location belongs to a configured submap."""

    path = str(ROOT / code)

    meta = MetaLoader(path).load()
    points = PointsLoader(path).load()

    valid_submaps = {
        item["Name"] for item in meta["Submaps"]
    }

    location_submaps = set(points["submap"])

    unknown = location_submaps - valid_submaps

    assert not unknown, f"Unknown submaps: {unknown}"

def test_germany_background_submaps():
    meta = MetaLoader(str(ROOT / "de")).load()
    assert {
        item["Name"] for item in meta["Submaps"]
        if item.get("Background", False)
    } == {"AUT", "BEL", "CHE", "CZE", "DNK", "FRA", "LIE", "LUX", "NED", "POL"}
    assert all("Background" not in label for label in meta["Text"])


@pytest.mark.parametrize("code, expected", [
    ("eu", "DZA IRN IRQ KAZ LBN MAR SYR TUN"),
    ("us", "BHS CAN CUB HTI MEX TCA"),
    ("ir", "AFG ARE ARM AZE BHR IRQ KWT OMN PAK QAT SAU TKM TUR UZB"),
])
def test_other_map_background_submaps(code, expected):
    meta = MetaLoader(str(ROOT / code)).load()
    assert {s["Name"] for s in meta["Submaps"] if s.get("Background")} == set(expected.split())


@pytest.mark.parametrize("modify, field", [
    (lambda m: m["Text"][0].update(Background=True), "Text"),
    (lambda m: m["Submaps"][0].update(Background="true"), "Submaps"),
    (lambda m: m["Submaps"][0].update(Color="not-a-color"), "Submaps"),
    (lambda m: m["Expansions"][0].update(Coords=[1, 0, 0, 1]), "Expansions"),
    (lambda m: m["Expansions"][0].update(Submaps=["UNKNOWN"]), "Expansions"),
    (lambda m: m["Expansions"][0].pop("x"), "Expansions"),
    (lambda m: m["Text Styles"]["Title"].update(fontsize=-1), "Text Styles"),
    (lambda m: m["Labels"]["Typography"].update(**{"Font Color": "not-a-color"}), "Labels.Typography"),
])
def test_invalid_metadata_reports_field(modify, field):
    from metadata.validation import validate_metadata

    meta = MetaLoader(str(ROOT / "de")).load()
    modify(meta)
    with pytest.raises(ValueError, match=field):
        validate_metadata(meta)


def test_invalid_inset_layout_name_is_rejected():
    from metadata.validation import validate_metadata
    meta = MetaLoader(str(ROOT / "eu")).load()
    meta["Inset Layout"]["Bottom Row"].append("UNKNOWN")
    with pytest.raises(ValueError, match="Inset Layout"):
        validate_metadata(meta)
