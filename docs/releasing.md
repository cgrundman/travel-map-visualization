# Publishing Travel Atlas releases

The Python renderer, map metadata, trip database and website source remain in
Git. Generated web maps, staged sites and release packages stay local (ignored
by Git). GitHub Releases store approved, versioned packages; GitHub Pages
serves one explicitly selected release. Daily rendering is not part of the site.

## First release: v0.1.0

This is a release candidate checklist, not a record of publication.

### 1. Prepare and commit the source

Review the visit dates, trip titles and map metadata. Confirm that Iran is
aspirational only and that the annual, monthly and trip views accurately show
recorded first visits. Check for any destinations or trip names you would not
want to publish. Verify VERSION is `0.1.0` and review CHANGELOG.md.
Commit any source changes before building a release.

```bash
git status --short
python -m pytest -m "not render"
python -m pytest -m render
node --test website/*.test.mjs
```

On a machine with ROS plugins interfering with pytest, use
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest`.

### 2. Generate the web assets

From the repository root with the usual virtual environment activated:

```bash
# Dry run: show how many assets need rendering.
python -m publishing.generate --kinds year month trip overview

# Generate all required static assets; rerunning skips current assets.
python -m publishing.generate --kinds year month trip overview --apply

# Stage a local website for visual review.
python -m publishing.site
python -m http.server 8000 --directory site
```

Visit http://localhost:8000. Inspect the map selector, annual selector, cumulative monthly timeline,
trip selector, zoom, labels, inset placement and overview images. Check that
playback starts at the earliest available month, waits for each frame,
and stops at the last month. The monthly completion counts should never
decrease as the timeline advances; annual reviews remain independent.
Legacy month-in-review assets do not satisfy the new history inventory.
Iran must expose only its aspirational overview. Stop the local server with
Ctrl+C. For this first release, MP4 animation generation is optional:

```bash
python -m publishing.generate --kinds animation --apply
```

If animations are ready and the budget permits, use the `full` profile in
the package step instead of `static`. The latter never includes an animation
even if one has been generated locally. A local preview may include more
assets than the chosen release profile.

### 3. Create and verify the package

Run the quality audit and inventory gate first. The local reports are ignored
by Git. Missing diagnostics require visual review, not automatic rejection.

```bash
python -m publishing.quality --profile static --output-dir reports/atlas
python -m publishing.preflight --profile static
```

For a previously built **unpublished candidate** at the same version, first
move its ZIP and sidecar together to a separate directory. A candidate built
before subsequent commits cannot pass the current source-commit check.
Never move or overwrite a published GitHub tag or its assets.

```bash
mkdir -p dist/candidates
# If this directory already exists, choose another unique name.
mkdir dist/candidates/before-viewer-update
mv dist/atlas-v0.1.0.zip dist/atlas-v0.1.0.sha256 dist/candidates/before-viewer-update/
```

Only run the move if both candidate files exist and have not been published.


```bash
python -m publishing.release --version 0.1.0 --profile static --check
python -m publishing.release --version 0.1.0 --profile static
python -m publishing.verify_release dist/atlas-v0.1.0.zip \
    --version 0.1.0 --commit "$(git rev-parse HEAD)"
python -m publishing.preflight --profile static --archive dist/atlas-v0.1.0.zip

# Optional: inspect exactly what will be deployed.
python -m publishing.verify_release dist/atlas-v0.1.0.zip --extract dist/review-v0.1.0
python -m http.server 8001 --directory dist/review-v0.1.0
```

Open http://localhost:8001 to check the packaged site, including its version
footer. The preflight rejects an incomplete or stale asset inventory. The
release ZIP and checksum must travel together. Do not edit the packaged files.
If the candidate needs changes before tagging/uploading, move the old local
candidate pair aside, commit the changes, and rebuild. Never replace a
published release's assets or move its tag.

### 4. Create and review a GitHub Release

Use `gh auth status` to confirm the CLI is authenticated. Install/authenticate
it first if necessary. After approval of the package, push the source and tag:

```bash
git push origin main
git tag -a v0.1.0 -m "Travel Atlas v0.1.0"
git push origin v0.1.0

python -m publishing.draft_release dist/atlas-v0.1.0.zip
python -m publishing.draft_release dist/atlas-v0.1.0.zip --apply
```

The second command uploads a draft, but does not publish. In GitHub Releases,
review the tag, notes and both assets. Add the user-facing release notes from
CHANGELOG.md, then publish the release manually. The site does not change yet.

### 5. Deploy the approved release

In Settings → Pages, select GitHub Actions as the publishing source (once).
In Actions, choose **Deploy Travel Atlas release**, select the default branch
and run the workflow with tag `v0.1.0`. Alternatively:

```bash
gh workflow run deploy.yml --ref main -f tag=v0.1.0
```

Wait for the workflow to succeed, then open the Pages URL from its deployment
environment. Confirm the footer shows v0.1.0 and each selector loads actual
media. Do not mark the release as deployed until this smoke test succeeds.

## Subsequent releases and rollback

Continue small development commits without changing the public website.
When a new release is ready, summarize changes in CHANGELOG.md, move the
previous release notes to their own version heading, and increment VERSION.
Use a patch release for corrections (0.1.1), a minor release for additional
capabilities or substantial data additions (0.2.0), and a major release for
a significant incompatible change. Commit the version and changelog together.

Repeat generation, review, packaging, tagging, draft creation, publication
and manual deployment with that new version. Keep older release assets and
tags intact. To roll back the website, manually rerun the deployment workflow
with an older published tag. The development branch need not be reverted.
