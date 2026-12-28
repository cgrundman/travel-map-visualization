from pathlib import Path

from PIL import Image

from publishing.webp import benchmark, optimize_staged_webp
from publishing.site import prepare_site


def test_lossless_reencoding_preserves_pixels_and_dimensions(tmp_path):
    source = tmp_path / "source.webp"
    Image.new("RGBA", (30, 20), (12, 45, 80, 128)).save(source, "WEBP", lossless=True, exact=True)
    before = source.read_bytes()
    result = benchmark(source, tmp_path / "comparison", lossy_quality=95)
    assert result["lossless_method6"]["pixel_identical"]
    assert source.read_bytes() == before
    with Image.open(tmp_path / "comparison/lossless.webp") as image:
        assert image.size == (30, 20)
    saved = optimize_staged_webp(source)
    assert saved >= 0
    assert len(before) - source.stat().st_size == saved


def test_staging_optimizes_only_copy_and_updates_catalog(tmp_path, monkeypatch):
    import json
    root = tmp_path / "assets"
    path = root / "eu/overview.webp"
    path.parent.mkdir(parents=True)
    Image.new("RGB", (20, 10), "navy").save(path, "WEBP", lossless=True)
    original = path.read_bytes()
    catalog = {"schema_version": 1, "maps": [{"id": "eu", "entries": [
        {"kind": "overview", "asset": {"path": "eu/overview.webp", "bytes": len(original)}}
    ]}]}
    stage = tmp_path / "site"
    prepare_site(root, stage, catalog=catalog, optimize_webp=True)
    assert path.read_bytes() == original
    staged = stage / "eu/overview.webp"
    assert staged.stat().st_size <= len(original)
    result = json.loads((stage / "catalog.json").read_text())
    assert result["maps"][0]["entries"][0]["asset"]["bytes"] == staged.stat().st_size
    assert catalog["maps"][0]["entries"][0]["asset"]["bytes"] == len(original)
