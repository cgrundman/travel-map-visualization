from datetime import date

import pytest
from PIL import Image

from publishing.catalog import PlannedMap, build_catalog
from publishing.preflight import compare_candidate
from publishing.release import package_site
from publishing.site import prepare_site
from publishing.version import read_version


def test_candidate_matches_expected_plan_and_source(tmp_path):
    source = tmp_path / "assets"
    entry = PlannedMap("eu", "year", "2026", "2026 · Year in review",
                       date(2026, 1, 1), date(2026, 12, 31), 10, ())
    path = source / entry.path
    path.parent.mkdir(parents=True)
    Image.new("RGB", (20, 10), "navy").save(path, "WEBP")
    catalog = build_catalog([entry], source, ["eu"])
    stage = tmp_path / "site"
    prepare_site(source, stage, catalog=catalog)
    commit = "a" * 40
    archive = package_site(stage, tmp_path / "dist", read_version(), commit, "static")
    rows = [{"path": entry.path.as_posix(), "width": 20, "height": 10}]
    assert compare_candidate(archive, [entry], rows, commit, read_version(), "static")["asset_count"] == 1
    with pytest.raises(ValueError, match="Unexpected candidate entry"):
        compare_candidate(archive, [], rows, commit, read_version(), "static")
    with pytest.raises(ValueError, match="dimensions differ"):
        compare_candidate(archive, [entry], [{**rows[0], "width": 99}], commit, read_version(), "static")
    with pytest.raises(ValueError, match="profile differs"):
        compare_candidate(archive, [entry], rows, commit, read_version(), "full")
