"""Audit the current publication inventory without modifying rendered assets."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from PIL import Image

from data.points_loader import PointsLoader
from data.trips_loader import MAP_CODES, load_trips
from publishing.catalog import build_plan
from publishing.generate import (CACHE_NAME, entry_fingerprint, entry_status,
                                 map_fingerprint, read_cache, renderer_fingerprint)
from publishing.verify_release import PROFILES
from utils.output_paths import WEB_ROOT


def audit_assets(root, plan, points, trips, cache):
    root = Path(root)
    renderer_hash = renderer_fingerprint(Path("."))
    hashes = {code: map_fingerprint(Path("."), code) for code in points}
    catalog_path = root / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else {"maps": []}
    listed = {entry["asset"]["path"]: entry
              for region in catalog["maps"] for entry in region["entries"]}
    rows = []
    for entry in plan:
        relative = entry.path.as_posix()
        path = root / entry.path
        fingerprint = entry_fingerprint(entry, points[entry.map], renderer_hash, hashes[entry.map], trips)
        status = entry_status(root, entry, fingerprint, cache)
        published = listed.get(relative, {})
        asset = published.get("asset", {})
        width, height, size = None, None, None
        if status != "missing":
            size = path.stat().st_size
            if path.suffix == ".webp":
                try:
                    with Image.open(path) as image:
                        if image.format != "WEBP":
                            raise ValueError("Unexpected image format")
                        width, height = image.size
                except (OSError, ValueError):
                    status = "invalid"
            elif status == "current":
                width, height = asset.get("width"), asset.get("height")
        catalog_matches = bool(asset) and size == asset.get("bytes") and (
            width == asset.get("width") and height == asset.get("height"))
        if entry.kind == "month":
            catalog_matches = catalog_matches and all(
                published.get(field) == entry.metadata()[field]
                for field in ("mode", "visited_destinations", "total_destinations", "new_destinations"))
        info = cache["entries"].get(relative, {})
        diagnostics = info.get("label_diagnostics") if status == "current" else None
        rows.append({"map": entry.map, "kind": entry.kind, "key": entry.key,
                     "path": relative, "status": status, "catalog_matches": catalog_matches,
                     "width": width, "height": height, "bytes": size,
                     "new_destinations": entry.new_destinations,
                     "visited_destinations": entry.visited_destinations,
                     "total_destinations": entry.total_destinations,
                     "labels_placed": diagnostics.get("placed") if diagnostics else None,
                     "labels_moved": diagnostics.get("moved") if diagnostics else None,
                     "unresolved": diagnostics.get("unresolved") if diagnostics else None,
                     "overlap_pairs": diagnostics.get("overlap_pairs") if diagnostics else None,
                     "leaders_suppressed": diagnostics.get("leaders_suppressed") if diagnostics else None})
    return rows


def summarize(rows):
    by_map = {}
    for row in rows:
        region = by_map.setdefault(row["map"], {"assets": 0, "current": 0, "bytes": 0, "kinds": Counter()})
        region["assets"] += 1
        region["current"] += row["status"] == "current"
        region["bytes"] += row["bytes"] or 0
        region["kinds"][row["kind"]] += 1
    return {"planned": len(rows), "statuses": dict(Counter(row["status"] for row in rows)),
            "media_bytes": sum(row["bytes"] or 0 for row in rows),
            "catalog_mismatches": sum(not row["catalog_matches"] for row in rows),
            "with_label_diagnostics": sum(row["unresolved"] is not None for row in rows),
            "assets_with_unresolved": sum((row["unresolved"] or 0) > 0 for row in rows),
            "by_map": by_map,
            "largest": sorted((row for row in rows if row["bytes"] is not None),
                              key=lambda row: row["bytes"], reverse=True)[:10],
            "needs_attention": [row for row in rows
                                if row["status"] != "current" or not row["catalog_matches"] or
                                (row["unresolved"] or 0) > 0 or (row["overlap_pairs"] or 0) > 0]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--profile", choices=PROFILES, default="static")
    parser.add_argument("--output-dir", type=Path, help="Optional directory for CSV and JSON reports.")
    args = parser.parse_args(argv)
    try:
        points = {code: PointsLoader(code).load() for code in MAP_CODES}
        trips = load_trips()
        plan = [entry for entry in build_plan(points, trips) if entry.kind in PROFILES[args.profile]]
        rows = audit_assets(args.asset_dir, plan, points, trips, read_cache(args.asset_dir / CACHE_NAME))
        summary = summarize(rows)
        print(json.dumps(summary, indent=2))
        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            with (args.output_dir / "atlas-quality.csv").open("w", newline="", encoding="utf-8") as file:
                if rows:
                    writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            (args.output_dir / "atlas-quality.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Quality audit stopped: {exc}\n")


if __name__ == "__main__":
    main()
