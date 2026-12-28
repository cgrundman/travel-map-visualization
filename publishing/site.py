"""Stage the static Travel Atlas, copying only the assets listed in its catalog."""

import argparse
from copy import deepcopy
import json
import shutil
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from publishing.catalog import ASPIRATIONAL_MAPS, ASPIRATIONAL_TITLE, write_catalog
from utils.output_paths import WEB_ROOT
from publishing.version import read_version
from publishing.webp import optimize_staged_webp

SITE_ROOT = Path("site")
SITE_SOURCE = Path(__file__).resolve().parents[1] / "website"
MARKER = ".atlas-build"
KINDS = {"year", "month", "trip", "overview", "animation"}


def asset_path(root, value):
    relative = PurePosixPath(value)
    if relative.is_absolute() or ".." in relative.parts or "\\" in value:
        raise ValueError(f"Unsafe catalog path: {value}")
    path = root.joinpath(*relative.parts)
    if not path.resolve().is_relative_to(root.resolve()) or path.suffix not in (".webp", ".mp4"):
        raise ValueError(f"Unsafe catalog asset: {value}")
    return path


def prepare_site(asset_root, output, source=SITE_SOURCE, max_bytes=950_000_000, catalog=None, optimize_webp=False):
    asset_root, output, source = map(Path, (asset_root, output, source))
    if (output.resolve().is_relative_to(asset_root.resolve())
            or asset_root.resolve().is_relative_to(output.resolve())
            or output.resolve().is_relative_to(source.resolve())
            or source.resolve().is_relative_to(output.resolve())):
        raise ValueError("Site output must be separate from source and asset directories.")
    if output.exists() and (not output.is_dir() or (any(output.iterdir()) and not (output / MARKER).is_file())):
        raise ValueError(f"Refusing to replace unmanaged directory: {output}")
    catalog = (deepcopy(catalog) if catalog is not None else
               json.loads((asset_root / "catalog.json").read_text(encoding="utf-8")))
    if catalog.get("schema_version") != 1:
        raise ValueError("Unsupported catalog schema.")
    catalog["atlas_version"] = read_version()
    files = {}
    for region in catalog["maps"]:
        region["entries"] = [entry for entry in region["entries"] if entry["kind"] in KINDS and (entry["kind"] != "month" or entry.get("mode") == "cumulative")]
        if region["id"] in ASPIRATIONAL_MAPS:
            # Old catalogs must not put simulated histories into the staged site.
            region["mode"] = "aspirational"
            region["entries"] = [entry for entry in region["entries"]
                                 if entry["kind"] == "overview"]
            for entry in region["entries"]:
                entry.update(title=ASPIRATIONAL_TITLE, start=None, end=None, new_destinations=0)
        for entry in region["entries"]:
            asset = entry["asset"]
            path = asset_path(asset_root, asset["path"])
            if not path.is_file() or path.stat().st_size != asset["bytes"]:
                raise ValueError(f"Missing or changed catalog asset: {path}")
            files[asset["path"]] = path
    total_bytes = sum(path.stat().st_size for path in files.values())
    if total_bytes > max_bytes and not optimize_webp:
        raise ValueError(f"Catalog assets total {total_bytes:,} bytes; budget is {max_bytes:,}.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".atlas-site-", dir=output.parent) as temp:
        stage = Path(temp) / "new"
        stage.mkdir()
        for filename in ("index.html", "styles.css", "app.js", "model.mjs"):
            shutil.copy2(source / filename, stage / filename)
        for relative, path in files.items():
            dest = stage / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
        if optimize_webp:
            saved = 0
            for relative in files:
                if relative.endswith(".webp"):
                    saved += optimize_staged_webp(stage / relative)
            for region in catalog["maps"]:
                for entry in region["entries"]:
                    asset = entry["asset"]
                    asset["bytes"] = (stage / asset["path"]).stat().st_size
            total_bytes -= saved
            print(f"Lossless staged optimization saved {saved:,} bytes.")
        if total_bytes > max_bytes:
            raise ValueError(f"Catalog assets total {total_bytes:,} bytes; budget is {max_bytes:,}.")
        write_catalog(catalog, stage / "catalog.json")
        (stage / MARKER).write_text("Generated Travel Atlas site\n", encoding="utf-8")
        (stage / ".nojekyll").touch()
        backup = Path(temp) / "previous"
        if output.exists():
            output.replace(backup)
        try:
            stage.replace(output)
        except OSError:
            if backup.exists():
                backup.replace(output)
            raise
    print(f"Site staged at {output}: {len(files)} media assets ({total_bytes:,} bytes).")
    return total_bytes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--output", type=Path, default=SITE_ROOT)
    parser.add_argument("--max-bytes", type=int, default=950_000_000)
    parser.add_argument("--optimize-webp", action="store_true", help="Optional pixel-identical recompression of staged copies.")
    args = parser.parse_args(argv)
    try:
        prepare_site(args.asset_dir, args.output, max_bytes=args.max_bytes, optimize_webp=args.optimize_webp)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Site staging stopped: {exc}\n")


if __name__ == "__main__":
    main()
