# Travel Atlas publishing roadmap

## Calendar and trip periods (commit 74)

Calendar first-visit selections are inclusive and share the same history filter:

- `--day YYYY-MM-DD`: new destinations on a single day.
- `--month YYYY-MM`: new destinations in a calendar month.
- `--year YYYY` or `--years START END`: annual selections.
- `--trip ID` or `--from YYYY-MM-DD --to YYYY-MM-DD`: selected trips.

In every period, earlier first visits stay as visited markers, later or unknown
visits stay unvisited, and selected first visits are labeled by default.
Regions retain their assigned colors for selected visits. Period subtitles
identify the selected dates. Repeat visits continue to use first-visit semantics.
The original `--date YYYY-MM-DD` remains a cumulative historical snapshot.
Reports retain `--monthly` and `--annual`; they are not rendering selections.
Animations retain their existing active-day label behavior.

## Web export profile (commit 75)

The default remains map-specific publication PNG. `--preview` remains a
100 DPI troubleshooting PNG. `--web` instead produces lossless WebP directly
from the same cropped RGBA buffer. Its default DPI is derived from the
smallest map glyph, targeting 10 pixels (provisional), with a 150–450 DPI
range and the existing step size. Override with `--dpi` when needed. The
existing MP4 exporter also supports `--web -o mp4`.

Examples (generated assets are ignored by Git):

```bash
python main.py -m eu --month 2026-12 --web
python main.py -m eu --year 2026 --web
python main.py --all-trips --web
python main.py -m eu --web -o mp4
```

The initial publication asset tree is `web_exports/{map}/calendar/{month|year}/{key}.webp`,
`web_exports/{map}/trips/{trip-id}.webp`, and
`web_exports/{map}/animation/history.mp4`, with optional overview, as-of,
and custom ranges. `--output-dir` overrides the asset root; `--name` overrides
the canonical filename (custom exports are not catalog entries). The web
profile excludes category filters and diagnostic overlays to avoid publishing
incomplete or debug assets under canonical names.

## Website catalog (commit 76)

Run from the repository root after rendering selected assets:

```bash
python -m publishing.catalog
python -m publishing.catalog --maps eu --asset-dir web_exports
python -m publishing.catalog --plan > /tmp/atlas-render-plan.json
```

The initial plan identifies one month and year per calendar period containing a
recorded first visit, each saved trip, and an overview/animation for each map
with visits. Daily publication is deferred while cartographic styling is
refined. The local `--day` renderer remains available, but even existing day
WebP assets are excluded from the plan and public catalog. This intentionally
does not generate empty calendar periods, custom filenames or ad-hoc ranges. Period keys, titles, start/end dates and
counts use unique first visits, not duplicate visits. The plan is separate
from the actual generated assets and does not render automatically.

The versioned `web_exports/catalog.json` contains only existing validated
canonical assets, grouped by map. Entries contain stable IDs, period/trip
metadata and relative URLs, format, actual dimensions and bytes. Video
entries additionally contain playable duration (inspected using ffprobe,
provided with FFmpeg). Invalid assets stop the manifest build, rather than
publishing broken links. The manifest is replaced atomically.

## Incremental generation (commit 77)

Use a dry run to inspect work before generating assets:

```bash
python -m publishing.generate --maps eu --kinds year month
python -m publishing.generate --maps eu --kinds year --key 2026 --apply
python -m publishing.generate --maps eu --kinds month --limit 2 --apply
```

The cache stores per-asset input fingerprints and output checksums in
`web_exports/.render-cache.json`. Changes to rendering code, metadata or map
assets invalidate the affected maps; date edits invalidate periods whose
rendered destination state changes. A manually generated or edited file is
not trusted automatically. Renders are validated in a temporary directory
before replacing old assets. The generated catalog lists only current cached
assets across all maps, even when generation is limited to one map or kind.

Dry runs never write files. `--apply --limit 0` refreshes the current catalog
without rendering. `--force` explicitly regenerates a selection. Prior
assets are not deleted, but stale/untracked files are excluded from the
incremental catalog. The older standalone catalog command still supports
manual exports. Changes to the native rendering environment outside the
recorded Python package versions may require `--force`.

## Static calendar website (commit 78)

The browser interface uses the generated catalog; it has no Python server
or JavaScript build dependency. Stage only the catalog's listed assets:

```bash
python -m publishing.site
python -m http.server 8000 --directory site
```

Open `http://localhost:8000`. Use the map, year and month selectors;
unpublished periods are not offered. Full-size map and download links are
available. Selections are reflected in the URL. Desktop and mobile layouts
share the same assets. `site/` is generated and ignored by Git. Staging
refuses to overwrite a non-managed directory, validates relative paths and
asset sizes, excludes daily maps, and checks a configurable 950 MB media
budget before replacing a previous generated build.

## Trip browser (commit 79)

The Trips tab uses the published trip titles and dates from the same
catalog. Choose a map and a named trip; the viewer displays the rendered
map, its date range and newly visited destination count. The current trip
is reflected in a shareable URL, and switching between Calendar and Trips
remembers the last selection within the same region.

## Animation player (commit 80)

The Animation tab selects the region's published MP4. Native browser play,
pause, seek, volume and fullscreen controls provide the timeline; no
duplicate frame images are published. The video loads metadata only, does
not autoplay, and stops when the user changes region or view. Its
duration, date range and recorded destination count are shown. Playback
advances per recorded visit day, rather than representing calendar time
linearly. An available overview raster is used as the video poster.

## Europe cartographic refinement

Europe's `Inset Layout` aligns the actual rendered inset frames in rows using
physical-point margins/gaps. Geographic bounds and requested inset dimensions
remain unchanged. The top two insets share their top edge, Switzerland sits
beneath them, and the bottom row shares a baseline. The period legend explains
new visits, earlier visits, unvisited destinations and regional coloration.
`Connect Offset Labels` reserves other destinations' anchors during grid
placement and tries alternative free cells when a leader would cross text or
another leader. Directly placed labels need no dot. Offset labels retain a
small destination dot even if no safe connection is possible; these exceptions
are listed in the render diagnostics. `Edge Clearance` keeps labels and
leaders away from the inset frame. The settings are enabled in Europe only.

## Aspirational Iran map

Iran is a development and aspirational destination catalogue, not part of the
visited travel history. Its synthetic dates indicate prepared locations and
remain available for local rendering experiments. The website plan publishes
only `ir/overview.webp` using progressive regional shading, preserving the
existing completeness view. It exposes no trip, calendar, animation or travel
counts for Iran, and the staged site removes Iran historical entries from older
catalogs as well. The map subtitle and website identify it as aspirational.

```bash
python -m publishing.generate --maps ir --kinds overview --apply
python -m publishing.site
```

## Atlas versions (commit 85)

The `VERSION` file and `CHANGELOG.md` identify the next approved release.
Staging a site adds `atlas_version` to its catalog and displays the version in the
footer. A source change does not deploy the site. Update VERSION and the changelog
when preparing another approved release.

## Release packages (commit 86)

Build a complete, versioned static atlas locally from a clean Git checkout.
Unlike staging a preview, this requires every planned asset in the selected
profile to be current in the incremental cache. The default `static` profile
includes year, month, trip and overview maps; `full` also includes MP4
animations. Iran remains an aspirational overview in both profiles.

```bash
python -m publishing.release --version 0.1.0 --profile static --check
python -m publishing.release --version 0.1.0 --profile static
python -m publishing.verify_release dist/atlas-v0.1.0.zip --version 0.1.0 --commit "$(git rev-parse HEAD)"
```

The build produces a ZIP and SHA-256 sidecar in ignored `dist/`. The ZIP
contains the site, its catalog, and `release.json` with the source commit,
version, profile, asset inventory and per-file SHA-256 hashes. Existing
versions are never overwritten. The package is limited to 950 MB of extracted
files. The verifier uses only Python's standard library. The source checkout
and the generated asset cache are not included in the release.

## GitHub Pages deployment (commit 87)

Enable GitHub Pages once in repository Settings → Pages → Build and
deployment → Source → GitHub Actions. Restrict the `github-pages`
deployment environment to the default branch.

The `Deploy Travel Atlas release` workflow is manual only. In the Actions tab
select the workflow, select the default branch, and enter a published stable
tag such as `v0.1.0`. It downloads the two named release assets, verifies the
ZIP checksum, source commit, version, inventory and catalog, then deploys
only the extracted site. No maps are rendered in GitHub Actions; ordinary
commits do not change the live site. A previously published release can be
redeployed using its original tag.

## Draft GitHub releases (commit 88)

Use the GitHub CLI (`gh`) for an explicit, draft-only upload. The default
invocation performs local verification and makes no network writes.

```bash
python -m publishing.draft_release dist/atlas-v0.1.0.zip
# After inspecting the verified package and committing all source changes:
git tag -a v0.1.0 -m "Travel Atlas v0.1.0"
git push origin v0.1.0
gh auth status
python -m publishing.draft_release dist/atlas-v0.1.0.zip --apply
```

The upload checks that the package version and source commit match both
the local and remote tags. It creates a draft release with the ZIP and
checksum, not a live publication. Review and publish the draft in GitHub
before selecting its tag in the Pages workflow.

## Publication quality audit (commit 90)

```bash
python -m publishing.quality --profile static --output-dir reports/atlas
```

The report matches the current first-visit/trip plan to existing files,
render-cache fingerprints and catalog entries. It reports map dimensions,
sizes, destination counts, missing/stale/modified assets and the largest
files. Empty periods with no first visits are intentionally not required.
Future static renders record available label layout counters in the cache;
older missing counters remain unknown, not zero. Animation diagnostics are
not treated as whole-video statistics. The audit never rerenders maps or
changes the catalog, and the CSV/JSON reports stay local under `reports/`.

## Interactive map viewing (commit 91)

The static map viewer fits each image inside its viewport. Plus/minus buttons
and keyboard shortcuts zoom it up to 800% of its fitted size. Focus the map
and scroll to zoom around the cursor; drag or use arrow keys to pan. Touch
devices can use the buttons and drag after zooming. Fit map resets the view.
Fullscreen uses the browser API when supported and an expanded in-page
viewer otherwise (Escape exits). Original download and full-size links remain
available; this changes only presentation, never raster resolution.

## Shareable selections (commit 92)

The website uses readable, catalog-backed links for each selection:

- `?map=eu&year=2026`
- `?map=de&month=2026-12`
- `?map=eu&trip=TRIP-ID`
- `?map=eu&animation=history`
- `?map=ir&overview=1`

Copy link copies the current selection (or exposes a selectable URL if
clipboard access is unavailable). Browser back/forward restores selections.
Legacy `map/view/period/key` links continue to work and are normalized;
unknown IDs fall back to the available catalog entries, not guessed files.

## WebP size comparison and optional optimization (commit 93)

Benchmark an actual map before changing publication compression:

```bash
python -m publishing.webp --map eu --kind year --key 2026 --lossy-quality 95 --output-dir reports/webp-eu-2026
```

The comparison reports byte savings, pixel equality, RGB error and encoding
time while preserving the original dimensions. The optional lossy sample is
for visual inspection only; average RGB error is not proof of label readability.
No generated map or cache entry is modified.

```bash
python -m publishing.site --optimize-webp
python -m publishing.release --version 0.1.0 --profile static --optimize-webp
```

These opt-in commands try a more expensive lossless encoding on staged WebP
copies and retain it only when smaller and exactly pixel-identical (including
alpha). Catalog sizes and package checksums reflect the actual copied files.
Normal release generation keeps the existing images, and the original high-DPI
render assets stay untouched. The release preflight conservatively checks the
original media budget. The browser requests the selected image or video, not
every catalog asset; previous image sources are cleared on empty/video views.

## Final release preflight (commit 94)

```bash
python -m publishing.preflight --profile static
python -m publishing.preflight --profile static --archive dist/atlas-v0.1.0.zip
```

The first command checks the clean source checkout and required current
assets/catalog coverage. The second additionally checks the candidate's
version, source commit, package integrity, website files, planned entries and
asset dimensions. Quality warnings are not a replacement for visual review.
The static website hides animation navigation when no animation is published.
GitHub Actions runs the website interaction tests independently of Python tests.
See [releasing.md](releasing.md) for the manual sign-off and publication steps.

## Cumulative monthly snapshots (commit 95)

The published monthly Calendar selection now depicts travel history through
the last day of the selected month, using a distinct canonical path
`web_exports/{map}/history/month/{YYYY-MM}.webp`. It counts each unique
destination once, preserves unvisited destinations in the denominator, and
uses the existing progressive regional shading. Prior and new visits appear
as visited markers, without a map full of labels. Annual review and trip
assets retain their first-visit period semantics and old paths. Local
`main.py --month` is still the separate month-in-review renderer.

The new plan contains months with recorded first visits; unused months are
not separately rendered. The catalog describes both new visits in the month
and cumulative visited/total counts. Old monthly period-review assets are
not accepted as cumulative history. Generate the new snapshots incrementally:

```bash
python -m publishing.generate --maps eu --kinds month --key 2026-12 --apply
python -m publishing.generate --kinds month --apply
```

Only monthly website snapshots need rerendering; older local period-review
images remain untouched. Existing regional and flag shading behavior is
reused; the monthly-only marker colors can be overridden with `History.Colors`
in map metadata.

## Monthly travel-history player (commit 96)

Calendar → History replaces the old year/month dropdown pair with a single
horizontal timeline across the selected map's complete recorded history.
Frames run chronologically from the earliest published first-visit month to
the latest; play, pause, previous, next and the slider all select the actual
monthly WebP files. No GIF or MP4 is needed. The player waits until the image
loads before advancing and preserves zoom/pan between consecutive frames.
History statistics distinguish cumulative visited/total, completion ratio
and new visits in the selected month. Year and Trips retain their existing
review semantics. `?map=eu&month=2026-12` opens December 2026 directly.

## Monthly history release checks (commit 97)

The quality report includes cumulative counts and rejects inconsistent
monthly catalog counts. Legacy period-review images are not staged as
history. Playback tests verify that it waits for a frame to load, preserves
zoom, advances chronologically, and stops at the last frame.
For an existing unpublished release candidate, archive its ZIP/checksum
pair, generate the monthly history snapshots, visually review the new
timeline, and then rebuild and verify the release from the new clean HEAD.
