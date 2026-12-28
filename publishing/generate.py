"""Incrementally generate website assets; dry-run unless --apply is supplied."""

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from analysis.map_filters import date_range_destinations
from data.points_loader import PointsLoader
from data.trips_loader import DEFAULT_TRIP_FILE, MAP_CODES, load_trips
from main import parse_args
from plotting.assets import AssetCache
from plotting.render import render_single_map
from metadata.meta_loader import MetaLoader
from publishing.history import month_snapshot, snapshot_metadata
from publishing.catalog import build_catalog, build_plan, inspect_asset, write_catalog
from utils.output_paths import WEB_ROOT, build_output_path

KINDS = ("year", "month", "trip", "overview", "animation")
CACHE_VERSION = 1
CACHE_NAME = ".render-cache.json"


def file_digest(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str,
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def fingerprint_files(root, paths):
    root = Path(root)
    return digest_json([(path.relative_to(root).as_posix(), file_digest(path))
                        for path in sorted(set(paths))])


def renderer_fingerprint(root):
    root = Path(root)
    paths = [root / "main.py", root / "requirements.txt"]
    for directory in ("analysis", "colormap", "data", "metadata", "plotting", "utils"):
        paths.extend((root / directory).rglob("*.py"))
    packages = ("matplotlib", "pandas", "geopandas", "pillow", "shapely", "cairosvg")
    return digest_json({"code": fingerprint_files(root, paths),
                        "python": sys.version.split()[0],
                        "packages": {package: version(package) for package in packages}})


def map_fingerprint(root, code):
    """Hash geographic assets and metadata, not dates in the location CSV."""
    root = Path(root)
    files = [path for path in (root / code).rglob("*")
             if path.is_file() and path.name != "locations.csv"
             and "__pycache__" not in path.parts]
    return fingerprint_files(root, files)


def entry_fingerprint(entry, points, renderer_hash, map_hash, trips):
    """Earlier periods stay cached when an existing site's future date changes."""
    if entry.kind == "month":
        points = month_snapshot(points, entry.end)
    elif entry.kind in ("year", "trip"):
        points = date_range_destinations(points, entry.start, entry.end)
    # Rendering derives geometry from latitude/longitude; no shapely serialization.
    columns = [column for column in points.columns if column != "geometry"]
    payload = points[columns].to_json(orient="split", index=False,
                                     date_format="iso", double_precision=15)
    trip = asdict(trips[entry.key]) if entry.kind == "trip" else None
    fingerprint = {"cache_version": CACHE_VERSION, "renderer": renderer_hash, "map": map_hash,
                   "entry": entry.metadata(), "args": entry.render_args,
                   "trip": trip, "points": payload}
    if entry.kind == "month":
        fingerprint["history_policy"] = file_digest(Path(__file__).with_name("history.py"))
    return digest_json(fingerprint)


def read_cache(path):
    if not path.exists():
        return {"version": CACHE_VERSION, "entries": {}}
    cache = json.loads(path.read_text(encoding="utf-8"))
    if cache.get("version") != CACHE_VERSION or not isinstance(cache.get("entries"), dict):
        raise ValueError(f"Unrecognized render cache: {path}")
    return cache


def entry_status(root, entry, fingerprint, cache):
    path = root / entry.path
    if not path.is_file():
        return "missing"
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Asset resolves outside the output directory: {path}")
    stored = cache["entries"].get(entry.path.as_posix())
    if not stored:
        return "untracked"
    if stored.get("fingerprint") != fingerprint:
        return "stale"
    return "current" if stored.get("sha256") == file_digest(path) else "modified"


def render_asset(entry, points, root, trip_file, assets, diagnostics=None):
    """Render into a temporary directory, validate, then atomically replace."""
    with TemporaryDirectory(prefix=".render-", dir=root) as temporary:
        args = [*entry.render_args, "--output-dir", temporary]
        if entry.kind == "trip":
            args.extend(["--trip-file", str(trip_file)])
        request = parse_args(args)
        if entry.kind == "month":
            metadata = snapshot_metadata(MetaLoader(entry.map).load(), entry.map, entry.key)
            report = render_single_map(month_snapshot(points, entry.end), request,
                                       assets=assets, metadata=metadata)
            candidate = build_output_path(request, "webp")
        else:
            report = render_single_map(points, request, assets=assets)
            candidate = Path(temporary) / entry.path
        if diagnostics is not None and report is not None and entry.kind != "animation":
            diagnostics.update({key: int(report[key]) for key in
                                ("placed", "moved", "overlap_pairs", "leaders_suppressed")})
            diagnostics["unresolved"] = len(report["unresolved"])
        inspect_asset(candidate)
        checksum = file_digest(candidate)
        destination = root / entry.path
        if not destination.parent.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Asset parent resolves outside the output directory: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        candidate.replace(destination)
        return checksum


def generate(args):
    codes = list(MAP_CODES)
    root = args.asset_dir
    points = {code: PointsLoader(code).load() for code in codes}
    trips = load_trips(args.trip_file)
    plan = build_plan(points, trips)
    cache_path = root / CACHE_NAME
    cache = read_cache(cache_path)
    renderer_hash = renderer_fingerprint(Path("."))
    map_hashes = {code: map_fingerprint(Path("."), code) for code in codes}
    fingerprints = {entry.path.as_posix():
                    entry_fingerprint(entry, points[entry.map], renderer_hash,
                                      map_hashes[entry.map], trips) for entry in plan}
    states = {entry.path.as_posix():
              entry_status(root, entry, fingerprints[entry.path.as_posix()], cache)
              for entry in plan}
    selected = [entry for entry in plan if entry.map in args.maps
                and entry.kind in args.kinds and (not args.key or entry.key in args.key)]
    pending = [entry for entry in selected
               if args.force or states[entry.path.as_posix()] != "current"]
    jobs = pending[:args.limit] if args.limit is not None else pending
    print(f"{len(selected)} selected; {len(selected) - len(pending)} current; "
          f"{len(pending)} need rendering; {len(jobs)} queued.")
    for entry in jobs:
        print(f"  {states[entry.path.as_posix()]:10} {entry.path.as_posix()}")
    if not args.apply:
        print("Dry run: no files written. Use --apply to render.")
        return

    root.mkdir(parents=True, exist_ok=True)

    def publish_current():
        current = [entry for entry in plan if states[entry.path.as_posix()] == "current"]
        catalog = build_catalog(current, root, codes)
        write_catalog(catalog, root / "catalog.json")
        print(f"Catalog: {len(current)} current assets.")

    # Remove stale references before a potentially long build. Never delete rasters.
    publish_current()
    assets_by_map = {}
    try:
        for index, entry in enumerate(jobs, 1):
            path = entry.path.as_posix()
            print(f"[{index}/{len(jobs)}] {path}", flush=True)
            assets = assets_by_map.setdefault(entry.map, AssetCache())
            diagnostics = {}
            checksum = render_asset(entry, points[entry.map], root, args.trip_file, assets, diagnostics)
            cache["entries"][path] = {"fingerprint": fingerprints[path], "sha256": checksum}
            if diagnostics:
                cache["entries"][path]["label_diagnostics"] = diagnostics
            write_catalog(cache, cache_path)
            states[path] = "current"
    finally:
        publish_current()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--trip-file", type=Path, default=DEFAULT_TRIP_FILE)
    parser.add_argument("--maps", nargs="+", choices=MAP_CODES, default=list(MAP_CODES))
    parser.add_argument("--kinds", nargs="+", choices=KINDS, default=list(KINDS))
    parser.add_argument("--key", action="append", help="Limit to a period or trip ID; repeat as needed.")
    parser.add_argument("--limit", type=int, help="Maximum number of renders (zero refreshes only the catalog).")
    parser.add_argument("--force", action="store_true", help="Regenerate selected assets even if current.")
    parser.add_argument("--apply", action="store_true", help="Actually write assets and refresh the catalog.")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative.")
    try:
        generate(args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Generation stopped: {exc}\n")


if __name__ == "__main__":
    main()
