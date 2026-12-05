import pandas as pd
import pytest

from data.categories import normalize_categories
from data.points_loader import PointsLoader


def test_optional_categories(tmp_path):
    (tmp_path / "locations.csv").write_text(
        "submap,name,latitude,longitude,date\nNI,A,51,9,20260101\n"
    )
    points = PointsLoader(str(tmp_path)).load()
    assert points["category"].tolist() == ["uncategorized"]


def test_category_normalization(tmp_path):
    (tmp_path / "locations.csv").write_text(
        "submap,name,latitude,longitude,date,category\n"
        "NI,A,51,9,20260101, Castle \nNI,B,52,10,,\n"
    )
    points = PointsLoader(str(tmp_path)).load()
    assert points["category"].tolist() == ["castle", "uncategorized"]


def test_invalid_category(tmp_path):
    (tmp_path / "locations.csv").write_text(
        "submap,name,latitude,longitude,date,category\nNI,A,51,9,,unknown\n"
    )
    with pytest.raises(ValueError, match="Unknown destination categories"):
        PointsLoader(str(tmp_path)).load()


def test_conflicting_category():
    points = pd.DataFrame({
        "submap": ["NI", "NI"], "name": ["A", "A"],
        "latitude": [51, 51], "longitude": [9, 9],
        "category": ["castle", "museum"],
    })
    with pytest.raises(ValueError, match="Conflicting destination categories"):
        normalize_categories(points)
