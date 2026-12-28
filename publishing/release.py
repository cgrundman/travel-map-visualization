"""Build an immutable release package from a complete, current asset inventory."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile

from data.points_loader import PointsLoader
from data.trips_loader import MAP_CODES, load_trips
from publishing.catalog import build_plan, build_catalog
from publishing.generate import (CACHE_NAME, entry_fingerprint, entry_status,
                                 map_fingerprint, read_cache, renderer_fingerprint)
from publishing.site import MARKER, prepare_site
from publishing.verify_release import MAX_BYTES, PROFILES, sha256, verify_release
from publishing.version import read_version, validate_version
from utils.output_paths import WEB_ROOT


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def clean_commit():
    if Path(git("rev-parse", "--show-toplevel")).resolve() != Path.cwd().resolve():
        raise ValueError("Run from the repository root.")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Commit or remove tracked/untracked source changes before building a release.")
    return git("rev-parse", "HEAD")


def require_current(root, plan, points, trips):
    cache = read_cache(root / CACHE_NAME)
    renderer_hash = renderer_fingerprint(Path("."))
    hashes = {code: map_fingerprint(Path("."), code) for code in points}
    pending = []
    for entry in plan:
        fingerprint = entry_fingerprint(entry, points[entry.map], renderer_hash,
                                        hashes[entry.map], trips)
        status = entry_status(root, entry, fingerprint, cache)
        if status != "current":
            pending.append(f"{status}: {entry.path}")
    if pending:
        details = "\n".join(pending[:12])
        raise ValueError(f"{len(pending)} required assets are not current. Run publishing.generate.\n{details}")


def package_site(site, output_dir, version, commit, profile):
    """Package a freshly staged site with checksums and verify before returning."""
    site, output_dir = Path(site), Path(output_dir)
    validate_version(version)
    if output_dir.resolve().is_relative_to(site.resolve()):
        raise ValueError("Release output cannot be inside the staged site.")
    output_dir.mkdir(parents=True, exist_ok=True)
    name = f"atlas-v{version}"
    output = output_dir / f"{name}.zip"
    checksum = output_dir / f"{name}.sha256"
    if output.exists() or checksum.exists():
        raise ValueError(f"Refusing to overwrite release {name}.")
    inventory = {p.relative_to(site).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256(p)}
                 for p in sorted(site.rglob("*")) if p.is_file() and p.name != MARKER}
    media = [item["bytes"] for path, item in inventory.items() if path.endswith((".webp", ".mp4"))]
    manifest = {"schema_version": 1, "version": version, "source_commit": commit,
                "profile": profile, "created_utc": datetime.now(timezone.utc).isoformat(),
                "asset_count": len(media), "media_bytes": sum(media), "files": inventory}
    metadata = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if sum(item["bytes"] for item in inventory.values()) + len(metadata.encode()) > MAX_BYTES:
        raise ValueError("Release exceeds deployment budget.")
    with TemporaryDirectory(prefix=".atlas-release-", dir=output_dir) as temp:
        archive_path = Path(temp) / output.name
        with ZipFile(archive_path, "w", compression=ZIP_STORED) as archive:
            for relative in inventory:
                archive.write(site / relative, relative)
            archive.writestr("release.json", metadata)
        checksum_path = Path(temp) / checksum.name
        checksum_path.write_text(f"{sha256(archive_path)}  {output.name}\n", encoding="utf-8")
        verify_release(archive_path, version, commit)
        # Exclusive hard links avoid replacing any existing version.
        output.hardlink_to(archive_path)
        try:
            checksum.hardlink_to(checksum_path)
        except OSError:
            output.unlink()
            raise
    print(f"Release: {output} ({len(media)} assets); checksum: {checksum}")
    return output


def build_release(args):
    version = validate_version(args.version)
    if version != read_version():
        raise ValueError("Requested version differs from VERSION.")
    commit = clean_commit()
    points = {code: PointsLoader(code).load() for code in MAP_CODES}
    trips = load_trips()
    plan = [entry for entry in build_plan(points, trips) if entry.kind in PROFILES[args.profile]]
    root = args.asset_dir
    require_current(root, plan, points, trips)
    catalog = build_catalog(plan, root, MAP_CODES)
    if sum(len(region["entries"]) for region in catalog["maps"]) != len(plan):
        raise ValueError("Catalog does not contain every required asset.")
    if sum(entry["asset"]["bytes"] for region in catalog["maps"] for entry in region["entries"]) > MAX_BYTES:
        raise ValueError("Media exceed deployment budget.")
    if args.check:
        print(f"Release preflight passed: {len(plan)} current assets ({args.profile}). No files written.")
        return
    with TemporaryDirectory(prefix="atlas-package-") as temp:
        site = Path(temp) / "site"
        prepare_site(root, site, catalog=catalog, optimize_webp=args.optimize_webp)
        if clean_commit() != commit:
            raise ValueError("Source changed during packaging.")
        package_site(site, args.output_dir, version, commit, args.profile)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--profile", choices=PROFILES, default="static")
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    parser.add_argument("--check", action="store_true", help="Check all required assets without writing a package.")
    parser.add_argument("--optimize-webp", action="store_true", help="Optional pixel-identical recompression of packaged copies.")
    args = parser.parse_args(argv)
    try:
        build_release(args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Release stopped: {exc}\n")


if __name__ == "__main__":
    main()
