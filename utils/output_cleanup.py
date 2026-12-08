"""Conservative cleanup of local, generated travel maps."""

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


LEGACY_DIAGNOSTICS = frozenset({
    "test_annual.png", "test_binary.png", "test_europe.png", "test_full.png",
    "test_progressive.png", "test_trip.png", "test_standard.png", "test_large.png",
    "test_historical.png", *(f"typography_{code}.png" for code in ("de", "eu", "us", "ir")),
})
LEGACY_PREVIEWS = frozenset(f"grid_{code}.png" for code in ("de", "eu", "us", "ir"))


@dataclass(frozen=True)
class CleanupCandidate:
    path: Path
    size: int
    reason: str


def tracked_outputs(root):
    """Fail closed if Git cannot identify protected, tracked paths."""
    top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                         capture_output=True, check=True, text=True).stdout.strip()
    if Path(top).resolve() != Path(root).resolve():
        raise ValueError("Run cleanup from the project repository root.")
    result = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--",
                             "plots", "previews", "gifs", "videos"],
                            capture_output=True, check=True)
    return {Path(os.fsdecode(path)) for path in result.stdout.split(b"\0") if path}


def regular_local_file(root, relative):
    """Never traverse a symlink, including directory components."""
    if relative.is_absolute() or ".." in relative.parts:
        return False
    candidate = root
    for part in relative.parts:
        candidate = candidate / part
        if candidate.is_symlink():
            return False
    return candidate.is_file()


def plan_cleanup(root, scope="obsolete", protected=None):
    """List obsolete known artifacts, or explicitly selected preview outputs."""
    root = Path(root)
    if scope not in {"obsolete", "previews"}:
        raise ValueError(f"Unknown cleanup scope: {scope}")
    protected = tracked_outputs(root) if protected is None else set(protected)
    candidates = []

    def add(relative, reason):
        if relative not in protected and regular_local_file(root, relative):
            candidates.append(CleanupCandidate(relative, (root / relative).stat().st_size, reason))

    if scope == "obsolete":
        for path in (root / "gifs").glob("*.gif"):
            add(path.relative_to(root), "retired GIF format")
        for name in LEGACY_DIAGNOSTICS:
            add(Path("plots") / name, "superseded diagnostic")
        for name in LEGACY_PREVIEWS:
            add(Path("previews") / name, "superseded grid preview")
        if regular_local_file(root, Path("plots/harz_elbe.png")):
            add(Path("plots/Harz_Elbe.png"), "older trip filename; current name exists")
    else:
        directory = root / "previews"
        if not directory.is_symlink():
            for current, dirs, files in os.walk(directory, followlinks=False):
                current = Path(current)
                dirs[:] = [name for name in dirs if not (current / name).is_symlink()]
                for name in files:
                    if Path(name).suffix.lower() == ".png" or name == "comparison.csv":
                        add((current / name).relative_to(root), "preview or calibration output")
    return sorted(candidates, key=lambda item: item.path.as_posix())


def clean_outputs(root=None, scope="obsolete", delete=False):
    root = Path.cwd() if root is None else Path(root)
    protected = tracked_outputs(root)
    items = plan_cleanup(root, scope, protected)
    print("DELETE MODE" if delete else "DRY RUN — no files will be deleted")
    for item in items:
        print(f"{item.path} | {item.size / 1024**2:.2f} MiB | {item.reason}")
    print(f"{len(items)} files, {sum(item.size for item in items) / 1024**2:.2f} MiB")
    if not delete:
        print("Add --delete-outputs to remove the listed files.")
        return items
    # Recheck the index and paths immediately before deleting; never remove directories.
    protected = tracked_outputs(root)
    for item in items:
        if item.path not in protected and regular_local_file(root, item.path):
            (root / item.path).unlink()
            print(f"Deleted {item.path}")
    return items
