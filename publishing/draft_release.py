"""Prepare a GitHub release draft without publishing or pushing tags."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from publishing.release import clean_commit, git
from publishing.verify_release import verify_release
from publishing.version import read_version


def remote_tag_commit(tag):
    ref = f"refs/tags/{tag}"
    result = git("ls-remote", "--tags", "origin", ref, f"{ref}^{{}}")
    refs = {name: commit for commit, name in (line.split() for line in result.splitlines())}
    return refs.get(f"{ref}^{{}}", refs.get(ref))


def create_draft(archive, apply=False):
    archive = Path(archive).resolve()
    commit = clean_commit()
    version = read_version()
    manifest = verify_release(archive, version, commit)
    tag = f"v{version}"
    checksum = archive.with_suffix(".sha256")
    print(f"Verified package: {archive.name} ({manifest['asset_count']} assets)")
    print(f"Draft release: {tag} at {commit}; profile: {manifest['profile']}")
    if not apply:
        print("Dry run: no GitHub changes. Tag and push the verified commit, then use --apply.")
        return
    if git("rev-parse", f"refs/tags/{tag}^{{commit}}") != commit:
        raise ValueError(f"Local {tag} does not point to the source commit.")
    if remote_tag_commit(tag) != commit:
        raise ValueError(f"Remote {tag} is missing or points to a different commit.")
    notes = (f"Travel Atlas {tag}\n\n"
             f"- Source commit: `{commit}`\n"
             f"- Publication profile: {manifest['profile']}\n"
             f"- Map/video assets: {manifest['asset_count']}\n\n"
             "Review the changelog and attached archive before publishing. "
             "Deployment is a separate manual GitHub Pages action.\n")
    with TemporaryDirectory(prefix="atlas-notes-") as temp:
        notes_file = Path(temp) / "notes.md"
        notes_file.write_text(notes, encoding="utf-8")
        subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--draft",
                        "--title", f"Travel Atlas {tag}", "--notes-file", str(notes_file),
                        str(archive), str(checksum)], check=True)
    print("Draft created. Review and publish it manually on GitHub.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--apply", action="store_true", help="Create a draft and upload the verified assets.")
    args = parser.parse_args(argv)
    try:
        create_draft(args.archive, args.apply)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Draft creation stopped: {exc}\n")


if __name__ == "__main__":
    main()
