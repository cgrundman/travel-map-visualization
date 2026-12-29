# Travel Map Visualization

[![Tests](https://github.com/cgrundman/travel-map-visualization/actions/workflows/tests.yml/badge.svg)](https://github.com/cgrundman/travel-map-visualization/actions/workflows/tests.yml)

**[Explore the Travel Atlas](https://cgrundman.github.io/travel-map-visualization/)** · [Releases](https://github.com/cgrundman/travel-map-visualization/releases) · [Publication guide](docs/atlas.md) · [Development roadmap](docs/roadmap.md)

An interactive personal travel atlas and Python cartography toolkit. The maps
combine geographic boundaries, curated destinations, first-visit dates, regional
completion, map-specific typography, and detailed geographic expansions.

The website offers:

- **History:** scrub or play month-end maps in chronological order. Each frame
  includes every destination visited by that date and shades regions by the
  proportion of their listed destinations visited.
- **Year:** annual reviews highlighting destinations first visited that year.
- **Trips:** named trips with the destinations first visited during their dates.
- High-resolution map zoom, pan, fullscreen, downloadable maps and shareable
  selection links.

Europe, Germany and the United States represent recorded travel history. Iran is
an aspirational development map of potential destinations; it is not a record
of visits.

<table>
  <tr>
    <td align="center"><a href="docs/examples/eu.webp"><img src="docs/examples/eu.webp" alt="Europe travel history" height="180"></a><br><b>Europe</b></td>
    <td align="center"><a href="docs/examples/de.webp"><img src="docs/examples/de.webp" alt="Germany travel overview" height="180"></a><br><b>Germany</b></td>
    <td align="center"><a href="docs/examples/us.webp"><img src="docs/examples/us.webp" alt="United States travel overview" height="180"></a><br><b>United States</b></td>
    <td align="center"><a href="docs/examples/ir.webp"><img src="docs/examples/ir.webp" alt="Iran aspirational destinations" height="180"></a><br><b>Iran · Aspirational</b></td>
  </tr>
</table>

These compressed examples are included in Git for illustration. The atlas uses
full-resolution WebP maps from versioned release packages rather than tracking
every generated image in the repository.

## Installation

### Clone the repository

```bash
git clone https://github.com/cgrundman/travel-map-visualization.git
cd travel-map-visualization
```

### Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Install FFmpeg for video output (Ubuntu)

~~~bash
sudo apt install ffmpeg
~~~

Static PNG maps and statistical reports work without FFmpeg.

### Generate a map

```bash
python main.py
```

## Project Structure

| Directory | Description |
|---|---|
| `data/` | Geographic data and location loading |
| `metadata/` | Map configuration and metadata loading |
| `plotting/` | Map rendering, asset caching and MP4 encoding |
| `colormap/` | Color palette generation |
| `utils/` | File management and utility functions |
| `docs/examples/` | Selected compressed README samples (tracked) |
| `plots/` | Generated static maps (local output) |
| `previews/` | Generated preview maps (local output) |
| `videos/` | Generated H.264 MP4 animations (local outputs) |
| `gifs/` | Legacy GIF animations |
| `analysis/` | Travel statistics and period filters |
| `publishing/` | Incremental asset generation, quality audits, versioned release packaging |
| `website/` | Static Travel Atlas frontend |
| `site/` | Staged website for local review (ignored) |
| `dist/` | Verified release archives and checksums (ignored) |
| `web_exports/` | Generated WebP maps, MP4 videos and catalog (local output) |
| `eu/` | Europe map configuration and locations |
| `de/` | Germany map configuration and locations |
| `us/` | United States map configuration and locations |
| `ir/` | Iran map configuration and locations |

## Rendering Workflow

1. Load map-specific metadata and plotting configuration.
2. Load geographic boundaries and background maps.
3. Import location coordinates and visit dates.
4. Calculate regional completion and location status.
5. Render geographic layers, markers and decorative overlays.
6. Export static PNG or WebP maps and optional H.264 MP4 videos.

Static geographic boundaries, SVG rasterizations and flag images are cached for each rendering run. Temporary animation frames are cleaned up automatically.

## Map Configuration

Map selection and output settings are provided through the command line.
Run `python main.py --help` for the full list.

| Option | Description |
|---|---|
| `-m, --map` | Map: de, eu, us, ir |
| `-s, --scale` | Rendering scale (1 to 5; automatic PNG DPI, MP4 1) |
| `--preview` | Scale-1 PNG in previews/ |
| `--web` | WebP maps or MP4 video in the canonical web asset tree |
| `--dpi` | Explicit static raster DPI override (100–600) |
| `-o, --output` | png, mp4, both |
| `-d, --duration` | Milliseconds per original visit frame (default 200) |
| `--fps` | Optional MP4 output frame rate (duplicates frames to preserve visit frames) |
| `--quality` | H.264 CRF (0 to 51, default 18; lower means higher quality) |
| `--date` | Cumulative historical snapshot |
| `--day` | First visits on YYYY-MM-DD |
| `--month` | First visits in YYYY-MM |
| `--year`, `--years` | Annual discoveries and annual batches |
| `--from`, `--to` | Inclusive trip date range |
| `--trip` | Render a named trip from the saved configuration |
| `--trip-file` | Use an alternative trip JSON file |
| `--list-trips` | List saved trips |
| `--all-trips` | Render every saved trip as a PNG |
| `--summary` | Print statistics for a named trip; optionally export its destinations with `--csv` |
| `--title` | Optional title for a trip map |
| `--labels` | none, active, period, all |
| `--label-placement` | manual or grid |
| `--label-debug` | Draw measured label bounds (PNG only) |
| `--category` | Limit maps or reports to one or more categories (repeatable) |
| `--color-mode` | progressive, binary, full |
| `--name`, `--output-dir` | Custom filename stem and output directory |

## Usage examples

```bash
# Standard PNG (map-specific DPI)
python main.py -m de

# Preview (100 DPI) and high-resolution export (500 DPI)
python main.py -m de --preview
python main.py -m de -s 5

# Animated travel history
python main.py -m eu -o mp4

# Static map and video
python main.py -m de -o both --duration 300 --fps 15 --quality 18

# Historical snapshot and annual maps
python main.py -m de --date 2025-12-31
python main.py -m eu --year 2026
python main.py -m de --years 2021 2026

# Trip map
python main.py -m de --from 2026-11-21 --to 2026-11-22 --title "Weekend" --name weekend

# Named trip map
python main.py --trip harz_elbe

# Statistics and export
python main.py -m eu --stats
python main.py -m de --annual --csv reports/de.csv
python main.py -m eu --chart reports/eu.png
```

`--duration` controls the time between travel events. By default, the video uses the corresponding native frame rate. A higher `--fps` duplicates frames for compatible playback without accelerating travel history. The start and end frames are held for five frame durations each. Odd image dimensions are padded by at most one pixel for H.264 compatibility.

Destination labels are independent of scale. Standard and historical PNG maps default to markers only; calendar-period and trip maps label their selected first visits; MP4 frames label the current visit day. Use `--labels none`, `active`, `period` (calendar-period/trip only), or `all` (all visited within the selected map data) to override. Unlabelled destinations retain their markers. A single-day trip can use the same start and end date.

Trip and annual maps highlight destinations first visited during the selected period; earlier visits remain visited markers and later or unknown visits remain unvisited. The data does not represent a complete log of repeat visits or actual routes. Historical, annual and trip maps support PNG output and WebP export with `--web`.

### Named trips

Save reusable trip configurations in the root `trips.json`:

```json
{
    "harz_elbe": {
        "title": "Harz & Elbe",
        "map": "de",
        "start": "2026-11-21",
        "end": "2026-11-22",
        "scale": 3,
        "color_mode": "binary"
    }
}
```

Generate that map with `python main.py --trip harz_elbe`. The output is
`plots/harz_elbe.png` by default. Trip IDs contain letters, digits, hyphens
or underscores, and start with a letter or digit. Dates are inclusive,
and scale and color mode are optional (automatic PNG DPI and binary by default).

You can override the saved map, scale, title and color mode on the command
line without editing the saved trip, or change the output filename and
directory:

```bash
python main.py --trip harz_elbe -s 1 --name harz_preview
python main.py --trip harz_elbe --trip-file my_trips.json --output-dir exports
```

Named trips use the existing date-range map renderer. Do not combine
`--trip` with manual dates, annual/historical selectors, MP4 output or
regular travel reports (use the dedicated `--summary` instead). The
configuration stores a date range, not a separate
log of destinations or repeat visits.

### Trip catalog, summaries and batch generation

```bash
# List saved trips (no geographic data is loaded)
python main.py --list-trips

# Print trip statistics without generating a map
python main.py --trip harz_elbe --summary

# Export the unique newly visited destinations
python main.py --trip harz_elbe --summary --csv reports/harz_elbe.csv

# Render every saved trip with its own map, title, dates and scale
python main.py --all-trips

# Preview all trips at scale 1 in a separate directory
python main.py --all-trips -s 1 --output-dir exports/trip_previews
```

Summaries count unique first visits, regions containing new destinations,
calendar days in the inclusive date range, and days with newly visited
destinations. Repeat visits to a previously discovered destination are
not counted. The optional CSV contains one row per new destination,
including its submap, name, coordinates and first-visit date. Use
`-m` with an individual summary if you want to examine a different map.

Batch generation uses each trip ID as its filename and processes trips
in chronological order. You can override scale, color mode and output
directory for the whole batch. Map, title and name overrides are not
allowed in batch mode, so each trip keeps its own settings and filename.
Existing PNGs with the same trip ID in the output directory are replaced.
The optional `--trip-file` works with all three trip commands.

PNG maps without an explicit scale use map-specific DPI calculated from a minimum glyph pixel height. Saved trip scales and explicit `-s` retain their meaning. Use `--dpi` to override PNG DPI directly. Use `--preview` for scale 1 in `previews/`. MP4 defaults to scale 1; `-o both` uses each format’s default unless `-s` explicitly sets both scales.

MP4 files are written to `videos/` by default and ignored by Git. Legacy GIFs and generated PNGs remain local and should not be tracked. The README uses curated compressed examples. Regenerate full-resolution maps locally when needed. For publishing videos, use a selected artifact or release attachment rather than adding every generated video to the repository.

## Travel Atlas publication

The website is a static HTML, CSS and JavaScript viewer; it does not run Python
in the browser. The static release includes cumulative monthly history
snapshots, annual reviews, named trips and overviews. Monthly snapshots are
generated using progressive regional completion; local `main.py --month`
continues to produce an individual month-in-review map.

Generate the publication inventory incrementally and preview the website:

```bash
# Dry run: show which assets need rendering.
python -m publishing.generate --kinds year month trip overview

# Render only missing or stale assets and refresh the catalog.
python -m publishing.generate --kinds year month trip overview --apply

# Audit and stage the website for review.
python -m publishing.quality --output-dir reports/atlas
python -m publishing.site
python -m http.server 8000 --directory site
```

Open [localhost:8000](http://localhost:8000). The generated catalog lists
verified current assets, and the website's monthly slider uses months with
recorded first visits (empty months are skipped). For a specific monthly
history snapshot:

```bash
python -m publishing.generate --maps eu --kinds month --key 2026-12 --apply
```

### Release workflow

Development commits do not automatically change the public atlas. Each
approved version has a source tag, verified ZIP package and SHA-256 checksum.
GitHub Releases stores the package, and a manually dispatched GitHub Actions
workflow deploys the selected version to GitHub Pages.

The default static release does not require MP4 animation generation; the
renderer retains optional MP4 support for local use and the full release
profile. See the [release checklist](docs/releasing.md), [changelog](CHANGELOG.md)
and [publishing guide](docs/atlas.md) for all steps, including rollback.

## Destination categories

Each map's `locations.csv` may contain an optional `category` column.
Allowed values are `city`, `town`, `castle`, `palace`, `museum`,
`religious`, `nature`, `historic`, `other`, and `uncategorized`.
Missing or blank categories default to `uncategorized`. Codes are
case-insensitive; a destination must have a consistent category across
its records. Existing CSV files do not need to be migrated all at once.

Examples:

```bash
python main.py -m de --category castle --category palace
python main.py -m eu --category nature --stats
python main.py --trip harz_elbe --summary --category museum
```

Category filters select the union of the specified categories. Map markers,
regional completion ratios, flags and report totals use only the selected
destinations. Empty foreground regions remain unvisited in progressive and
binary modes; background polygons retain their usual colors. Full color
mode keeps its explicit meaning. Unfiltered completion reports and trip
summaries also show category breakdowns; trip CSV exports include the
category. A batch skips maps with no destinations in the selected categories.

## Generated outputs and Git

The `plots/`, `previews/`, `videos/`, `gifs/`, `reports/`, `exports/`, `web_exports/`, `site/` and `dist/` directories are ignored. If updating from an older checkout with tracked generated outputs, run `git rm -r --cached --ignore-unmatch plots gifs videos exports previews reports` once; this removes only their index entries, leaving local files intact. Commit the change. Existing historical Git blobs are unaffected.

## Tests

```bash
python -m pip install -r requirements-dev.txt
env -u PYTHONPATH python -m pytest
node --test website/*.test.mjs
```

The full suite also renders static maps using real geographic assets. To run only fast tests or only rendering integration tests, respectively:

```bash
env -u PYTHONPATH MPLBACKEND=Agg python -m pytest -m "not render"
env -u PYTHONPATH MPLBACKEND=Agg python -m pytest -m render
```

The test suite includes MP4 encoding with small synthetic frames when FFmpeg is installed. On machines with ROS sourced, removing the inherited PYTHONPATH prevents external ROS pytest plugins from leaking into the virtual environment.

## Acknowledgements

Resources:
 - [GeoPandas](https://geopandas.org/en/latest/index.html)
 - [National Parks System](https://www.nps.gov/index.htm)
 - [Google Maps](https://maps.google.com/)

Map Data and Shapefiles:
 - [geoBoundaries](https://www.geoboundaries.org/)

## Grid-based labels

All four maps default to grid placement. Use `--label-placement grid` to select it explicitly. Existing label coordinates are preferred positions; add optional `label_locked=true` to a CSV row to prevent automatic movement. The algorithm preserves non-conflicting originals, tries nearest grid offsets for collisions, and prints unresolved names without hiding labels. Use `--label-placement manual` for the previous positions. `--label-debug` outlines label footprints in blue (original), green (moved) or red (unresolved).

Automatic DPI uses the measured height of the configured font’s representative glyph (default `x`), a target pixel height, and rounded DPI steps within map-specific bounds. This improves native-resolution legibility; it does not enlarge labels relative to the map.

See [the cartography review](docs/cartography-review.md) for map-specific settings and known dense-label limitations.

Optional grid-derived typography: set `Labels.Grid.Glyph Height Ratio` (for
example `0.8`) to derive font size from `Cell Height`. `Fit Text` defaults to
`Hg` (ascenders and descenders); DPI uses its separate lowercase `x` sample.
The collision footprint still includes the full text extent, outline and padding.
Without a ratio, the existing explicit font size is retained.

Compare the existing typography with six grid/font candidates using
`python main.py -m de --year 2025 --calibrate-labels`. The 100 DPI diagnostic
images and `comparison.csv` are written under `previews/calibration/de_2025/`.
The utility does not edit map metadata. Re-running replaces these named previews.

Calibration reports both failed placements (`unresolved`) and actual final
conflicts (`conflicting_labels`, `overlap_pairs`, `obstacle_conflicts`), plus
leader counts and mean/max movement in points. Red diagnostic rectangles now
mark all final conflict participants, including labels affected by a failed
neighbor. Mean displacement includes stationary labels.

Individual expansion entries can override inherited `Labels.Grid` and
`Labels.Typography` values. For example, inside an expansion object:

```json
"Labels": {"Grid": {"Cell Height": 4, "Cell Width": 2, "Glyph Height Ratio": 0.8}}
```

Compare only one inset's settings using `--calibrate-labels --calibrate-expansion 0`
with an annual map (zero-based index in `Expansions`). The comparison includes
per-axis conflict metrics and identifies the corresponding expansion index.
The global placement switch applies to all axes; the inset overrides its dimensions.

Automatic DPI uses the smallest glyph across the main map and all expansions.
If the configured maximum DPI cannot meet the target glyph height, the console
and calibration CSV report the shortfall rather than silently claiming that
the target was met. Explicit DPI/scale and 100 DPI previews still override it.

Use `--profile-render` on PNG commands to print time spent building geographic
layers, resolving labels, and exporting the cropped PNG. Candidate offsets
are cached; immutable rectangle sets are copied without re-creating every box.

For expansion destinations, saved label coordinates are only used when they
lie within that expansion's geographic bounds. Older main-map-offset label
coordinates fall back to the actual destination; the grid then resolves local
collisions. This does not rewrite the destination CSV or alter main-map positions.

### Cleaning local output files

```bash
python main.py --clean-outputs                         # dry run
python main.py --clean-outputs --delete-outputs        # explicitly delete
python main.py --clean-outputs --cleanup-scope previews # review all preview/calibration files
```

The default scope selects discontinued GIFs and known historical diagnostic
filenames, not arbitrary named plots, current videos, annual maps or trips.
The optional `previews` scope includes PNG and calibration `comparison.csv`
files under `previews/`. Add `--delete-outputs` only after inspecting the list.
Both scopes protect Git-tracked paths and reject symlinks. No directories,
curated README artwork, source data or custom output directories are deleted.

PNG export crops the raw rendered RGBA buffer and encodes the final output once,
without an intermediate full-size PNG. Output dimensions, cropping and lossless
PNG compression are unchanged. Use `--profile-render` to measure the export
stage on your machine.

## License

[MIT](LICENSE)
