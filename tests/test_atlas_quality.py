from datetime import date

from PIL import Image

from publishing.catalog import PlannedMap, build_catalog, write_catalog
from publishing.generate import file_digest
from publishing.quality import audit_assets, summarize


def test_audit_identifies_missing_and_unknown_diagnostics(tmp_path, monkeypatch):
    from publishing import quality
    monkeypatch.setattr(quality, "renderer_fingerprint", lambda *_: "renderer")
    monkeypatch.setattr(quality, "map_fingerprint", lambda *_: "map")
    monkeypatch.setattr(quality, "entry_fingerprint", lambda *_: "fingerprint")
    def entry(key):
        return PlannedMap("eu", "year", key, key, date(int(key), 1, 1),
                          date(int(key), 12, 31), 10, ())
    present, missing = entry("2025"), entry("2026")
    path = tmp_path / present.path
    path.parent.mkdir(parents=True)
    Image.new("RGB", (16, 10), "navy").save(path, "WEBP")
    write_catalog(build_catalog([present, missing], tmp_path, ["eu"]), tmp_path / "catalog.json")
    record = {"fingerprint": "fingerprint", "sha256": file_digest(path)}
    cache = {"entries": {present.path.as_posix(): record}}
    rows = audit_assets(tmp_path, [present, missing], {"eu": None}, {}, cache)
    assert rows[0]["width"] == 16 and rows[0]["catalog_matches"]
    assert rows[0]["unresolved"] is None
    assert rows[1]["status"] == "missing"
    assert summarize(rows)["with_label_diagnostics"] == 0
    record["label_diagnostics"] = {"placed": 8, "moved": 2, "unresolved": 1, "overlap_pairs": 1}
    rows = audit_assets(tmp_path, [present, missing], {"eu": None}, {}, cache)
    summary = summarize(rows)
    assert summary["with_label_diagnostics"] == 1
    assert summary["assets_with_unresolved"] == 1
    assert summary["statuses"] == {"current": 1, "missing": 1}
    assert summary["by_map"]["eu"]["assets"] == 2
