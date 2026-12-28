"""Final local release gate: inventory, catalog, and optionally the candidate ZIP."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

from data.points_loader import PointsLoader
from data.trips_loader import MAP_CODES, load_trips
from publishing.catalog import build_plan
from publishing.generate import CACHE_NAME, read_cache
from publishing.quality import audit_assets, summarize
from publishing.release import clean_commit
from publishing.site import SITE_SOURCE
from publishing.verify_release import MAX_BYTES, PROFILES, sha256, verify_release
from publishing.version import read_version
from utils.output_paths import WEB_ROOT


def compare_candidate(archive, plan, rows, commit, version, profile, source=SITE_SOURCE):
    manifest = verify_release(archive, version, commit)
    if manifest["profile"] != profile:
        raise ValueError("Candidate profile differs from requested profile.")
    for filename in ("index.html", "styles.css", "app.js", "model.mjs"):
        if manifest["files"][filename]["sha256"] != sha256(Path(source) / filename):
            raise ValueError(f"Candidate website differs from source: {filename}")
    expected = {(entry.map, entry.kind, entry.key): entry for entry in plan}
    dimensions = {row["path"]: (row["width"], row["height"]) for row in rows}
    seen = set()
    with ZipFile(archive) as file:
        catalog = json.loads(file.read("catalog.json"))
    for region in catalog["maps"]:
        map_id = region["id"]
        if region.get("mode") != ("aspirational" if map_id == "ir" else "travel"):
            raise ValueError(f"Invalid candidate map mode: {map_id}")
        for item in region["entries"]:
            key = (map_id, item["kind"], item["key"])
            entry = expected.get(key)
            if entry is None or key in seen:
                raise ValueError(f"Unexpected candidate entry: {key}")
            seen.add(key)
            actual = {field: item.get(field) for field in entry.metadata()}
            if actual != entry.metadata() or item["asset"]["path"] != entry.path.as_posix():
                raise ValueError(f"Candidate entry metadata differs from plan: {key}")
            if (item["asset"].get("width"), item["asset"].get("height")) != dimensions[entry.path.as_posix()]:
                raise ValueError(f"Candidate image dimensions differ from audited asset: {key}")
    if seen != set(expected):
        raise ValueError("Candidate omits required plan entries.")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--profile", choices=PROFILES, default="static")
    parser.add_argument("--archive", type=Path, help="Also verify the final release candidate against HEAD and the current plan.")
    args = parser.parse_args(argv)
    try:
        version = read_version()
        commit = clean_commit()
        points = {code: PointsLoader(code).load() for code in MAP_CODES}
        trips = load_trips()
        plan = [entry for entry in build_plan(points, trips) if entry.kind in PROFILES[args.profile]]
        rows = audit_assets(args.asset_dir, plan, points, trips, read_cache(args.asset_dir / CACHE_NAME))
        summary = summarize(rows)
        incomplete = [row for row in rows if row["status"] != "current" or not row["catalog_matches"]]
        if incomplete:
            raise ValueError(f"{len(incomplete)} required assets are missing, stale or not in the current catalog. Run publishing.generate.")
        if summary["media_bytes"] > MAX_BYTES:
            raise ValueError("Media exceed publication budget.")
        print(f"Inventory: {len(rows)} current assets, {summary['media_bytes']:,} bytes.")
        print(f"Label diagnostics available for {summary['with_label_diagnostics']} of {len(rows)} assets; "
              f"{summary['assets_with_unresolved']} have known unresolved placements.")
        print("Review label readability and leader lines visually; missing diagnostics are not a pass.")
        if args.archive:
            compare_candidate(args.archive, plan, rows, commit, version, args.profile)
            print(f"Verified release candidate v{version}, profile {args.profile}, source {commit}.")
        else:
            print("Inventory passed. Supply --archive after packaging to check the release candidate.")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Preflight stopped: {exc}\n")


if __name__ == "__main__":
    main()
