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
