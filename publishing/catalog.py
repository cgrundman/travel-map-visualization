"""Build the website's static catalog from travel data and existing web assets."""

import argparse
import json
import subprocess
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace

import pandas as pd
from PIL import Image

from analysis.periods import parse_month, selected_period
from analysis.travel_stats import first_visits
from data.points_loader import PointsLoader
from data.trips_loader import DEFAULT_TRIP_FILE, MAP_CODES, load_trips
from utils.output_paths import WEB_ROOT
from publishing.history import publication_asset_path

MAP_NAMES = {"eu": "Europe", "de": "Germany", "us": "United States", "ir": "Iran"}
ASPIRATIONAL_MAPS = frozenset({"ir"})
ASPIRATIONAL_TITLE = "Aspirational destinations"


@dataclass(frozen=True)
class PlannedMap:
    map: str
    kind: str
    key: str
    title: str
    start: date | None
    end: date | None
    new_destinations: int
    render_args: tuple[str, ...]
    visited_destinations: int | None = None
    total_destinations: int | None = None

    @property
    def path(self):
        return publication_asset_path(self.map, self.kind, self.key)

    def metadata(self):
        result = {
            "id": f"{self.map}:{self.kind}:{self.key}",
            "kind": self.kind, "key": self.key, "title": self.title,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
            "new_destinations": self.new_destinations,
        }
        if self.kind == "month":
            result.update(mode="cumulative", visited_destinations=self.visited_destinations,
                          total_destinations=self.total_destinations)
        return result


def calendar_entries(code, dates, total):
    """Plan cumulative month-end snapshots and individual annual reviews."""

    for kind, frequency in (("month", "M"), ("year", "Y")):
        periods = dates.dt.to_period(frequency)
        for key, count in periods.value_counts(sort=False).sort_index().items():
            value = str(key)
            selection = {"month": parse_month, "year": int}[kind](value)
            period = selected_period(SimpleNamespace(**{kind: selection}))
            if kind == "month":
                yield PlannedMap(code, kind, value, f"{value} · Travel history",
                                 period.start, period.end, int(count),
                                 ("-m", code, "--web", "--date", period.end.isoformat(),
                                  "--color-mode", "progressive", "--labels", "none"),
                                 int(dates.le(pd.Timestamp(period.end)).sum()), total)
            else:
                yield PlannedMap(code, kind, value, period.subtitle, period.start, period.end,
                                 int(count), ("-m", code, "--web", f"--{kind}", value))


def build_plan(points_by_map, trips):
    """Return a deterministic inventory of intended web assets, without rendering."""
    entries = []
    for code, points in points_by_map.items():
        if code in ASPIRATIONAL_MAPS:
            # Synthetic dates are development markers, not travel history.
            entries.append(PlannedMap(code, "overview", "overview", ASPIRATIONAL_TITLE,
                                      None, None, 0,
                                      ("-m", code, "--web", "--color-mode", "progressive")))
            continue
        sites = first_visits(points)
        dates = sites.dropna()
        entries.extend(calendar_entries(code, dates, len(sites)))
        for trip in sorted(trips.values(), key=lambda item: (item.start, item.key)):
            if trip.map != code:
                continue
            count = dates.between(pd.Timestamp(trip.start), pd.Timestamp(trip.end)).sum()
            entries.append(PlannedMap(
                code, "trip", trip.key, trip.title, trip.start, trip.end, int(count),
                ("--web", "--trip", trip.key),
            ))
        if not dates.empty:
            start, end = dates.min().date(), dates.max().date()
            entries.append(PlannedMap(code, "overview", "overview", "Travel history",
                                      start, end, len(dates), ("-m", code, "--web")))
            entries.append(PlannedMap(code, "animation", "history", "Animated travel history",
                                      start, end, len(dates), ("-m", code, "--web", "-o", "mp4")))
    return sorted(entries, key=lambda item: (item.map, item.kind, item.key))


def inspect_asset(path):
    """Inspect an existing raster or video; do not advertise broken assets."""
    size = path.stat().st_size
    if not size:
        raise ValueError(f"Empty web asset: {path}")
    if path.suffix == ".webp":
        with Image.open(path) as image:
            if image.format != "WEBP":
                raise ValueError(f"Expected WebP: {path}")
            width, height = image.size
            image.load()
        return {"format": "webp", "width": width, "height": height, "bytes": size}
    if path.suffix == ".mp4":
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:format=format_name,duration", "-of", "json", str(path)],
            capture_output=True, text=True, check=True,
        )
        info = json.loads(result.stdout)
        if not info.get("streams") or "mp4" not in info.get("format", {}).get("format_name", "").split(","):
            raise ValueError(f"Expected an MP4 video stream: {path}")
        video = info["streams"][0]
        if video["width"] <= 0 or video["height"] <= 0:
            raise ValueError(f"Invalid MP4 dimensions: {path}")
        return {"format": "mp4", "width": video["width"], "height": video["height"],
                "bytes": size, "duration_seconds": float(info["format"]["duration"])}
    raise ValueError(f"Unsupported web asset: {path}")


def build_catalog(plan, asset_root, map_codes):
    """Only include canonical assets that exist and can be inspected."""
    root = Path(asset_root)
    maps = {code: {"id": code, "name": MAP_NAMES[code],
                   "mode": "aspirational" if code in ASPIRATIONAL_MAPS else "travel",
                   "entries": []} for code in map_codes}
    for entry in plan:
        if entry.map in ASPIRATIONAL_MAPS and entry.kind != "overview":
            continue
        path = root / entry.path
        if not path.is_file():
            continue
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Web asset must remain inside the asset root: {path}")
        asset = {"path": entry.path.as_posix(), **inspect_asset(path)}
        metadata = entry.metadata()
        if entry.map in ASPIRATIONAL_MAPS:
            metadata.update(title=ASPIRATIONAL_TITLE, start=None, end=None, new_destinations=0)
        maps[entry.map]["entries"].append({**metadata, "asset": asset})
    return {"schema_version": 1, "maps": list(maps.values())}


def write_catalog(catalog, path):
    """Replace the manifest atomically after all asset validation succeeds."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump(catalog, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--maps", nargs="+", choices=MAP_CODES, default=list(MAP_CODES))
    parser.add_argument("--trip-file", type=Path, default=DEFAULT_TRIP_FILE)
    parser.add_argument("--plan", action="store_true", help="Print planned render requests as JSON; do not write a catalog.")
    args = parser.parse_args(argv)
    try:
        codes = list(dict.fromkeys(args.maps))
        points = {code: PointsLoader(code).load() for code in codes}
        plan = build_plan(points, load_trips(args.trip_file))
        if args.plan:
            # Paths are relative to the chosen asset root; the caller sets output-dir.
            records = []
            for entry in plan:
                render_args = list(entry.render_args)
                if entry.kind == "trip":
                    render_args.extend(["--trip-file", str(args.trip_file)])
                records.append({"map": entry.map, **entry.metadata(),
                                "path": entry.path.as_posix(), "render_args": render_args})
            print(json.dumps(records, ensure_ascii=False, indent=2))
            return
        catalog = build_catalog(plan, args.asset_dir, codes)
        target = args.asset_dir / "catalog.json"
        write_catalog(catalog, target)
        published = sum(len(item["entries"]) for item in catalog["maps"])
        print(f"Catalog: {published} of {len(plan)} planned assets available. Saved to {target}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Catalog build stopped: {exc}\n")


if __name__ == "__main__":
    main()
