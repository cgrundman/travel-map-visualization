"""Verify a versioned atlas archive before extracting; standard library only."""
import argparse
import hashlib
import json
import re
import shutil
import stat
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from publishing.version import validate_version

MAX_BYTES = 950_000_000
WEB_FILES = {"index.html", "styles.css", "app.js", "model.mjs", "catalog.json", ".nojekyll"}
PROFILES = {"static": {"year", "month", "trip", "overview"},
            "full": {"year", "month", "trip", "overview", "animation"}}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def safe_path(name):
    if (not name or "\\" in name or ":" in name or
            any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError(f"Unsafe archive path: {name}")
    return name


def read_json(archive, name):
    if archive.getinfo(name).file_size > 10_000_000:
        raise ValueError(f"Metadata too large: {name}")
    return json.loads(archive.read(name))


def verify_release(path, version=None, commit=None, extract=None, checksum=None):
    path = Path(path)
    checksum = Path(checksum) if checksum else path.with_suffix(".sha256")
    if checksum.read_text(encoding="utf-8").strip() != f"{sha256(path)}  {path.name}":
        raise ValueError("Archive checksum mismatch.")
    with ZipFile(path) as archive:
        names = set()
        total = 0
        for info in archive.infolist():
            name = safe_path(info.filename)
            if name in names or info.is_dir() or stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError(f"Unexpected or duplicate archive member: {name}")
            names.add(name)
            total += info.file_size
        if total > MAX_BYTES or not WEB_FILES | {"release.json"} <= names:
            raise ValueError("Archive exceeds the deployment budget or lacks required files.")
        manifest = read_json(archive, "release.json")
        actual_version = validate_version(manifest["version"])
        actual_commit = manifest["source_commit"]
        profile = manifest["profile"]
        if (manifest["schema_version"] != 1 or profile not in PROFILES or
                not re.fullmatch(r"[0-9a-f]{40}", actual_commit)):
            raise ValueError("Unsupported release manifest.")
        if path.name != f"atlas-v{actual_version}.zip":
            raise ValueError("Archive filename does not match release version.")
        if version is not None and validate_version(version) != actual_version:
            raise ValueError("Release version mismatch.")
        if commit is not None and commit != actual_commit:
            raise ValueError("Release source commit mismatch.")
        files = manifest["files"]
        if set(files) != names - {"release.json"}:
            raise ValueError("Manifest files do not match archive.")
        for name, metadata in files.items():
            with archive.open(name) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if metadata != {"bytes": archive.getinfo(name).file_size, "sha256": digest}:
                raise ValueError(f"File checksum or size mismatch: {name}")
        catalog = read_json(archive, "catalog.json")
        if catalog["schema_version"] != 1 or catalog["atlas_version"] != actual_version:
            raise ValueError("Catalog version mismatch.")
        media = set()
        for region in catalog["maps"]:
            for entry in region["entries"]:
                asset = entry["asset"]
                name = safe_path(asset["path"])
                if (entry["kind"] not in PROFILES[profile] or
                        (region["id"] == "ir" and entry["kind"] != "overview") or
                        not name.endswith((".webp", ".mp4")) or name in media or
                        name not in files or files[name]["bytes"] != asset["bytes"]):
                    raise ValueError(f"Invalid catalog entry: {name}")
                media.add(name)
        if (media != names - WEB_FILES - {"release.json"} or
                len(media) != manifest["asset_count"] or
                sum(files[name]["bytes"] for name in media) != manifest["media_bytes"]):
            raise ValueError("Catalog media do not match release inventory.")
        if extract is not None:
            output = Path(extract)
            if output.exists() or output.is_symlink():
                raise ValueError(f"Extraction target already exists: {output}")
            output.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(prefix=".atlas-extract-", dir=output.parent) as temp:
                stage = Path(temp) / "site"
                stage.mkdir()
                for name in names:
                    destination = stage / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(name) as source, destination.open("wb") as target:
                        shutil.copyfileobj(source, target)
                stage.rename(output)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--version")
    parser.add_argument("--commit")
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--checksum", type=Path)
    args = parser.parse_args(argv)
    try:
        manifest = verify_release(args.archive, args.version, args.commit, args.extract, args.checksum)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        parser.exit(1, f"Verification stopped: {exc}\n")
    print(f"Verified atlas v{manifest['version']}: {manifest['asset_count']} assets, {manifest['profile']} profile.")


if __name__ == "__main__":
    main()
