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
python main.py -m eu --day 2026-12-24 --web
python main.py -m eu --year 2026 --web
python main.py --all-trips --web
python main.py -m eu --web -o mp4
```

The canonical asset tree is `web_exports/{map}/calendar/{day|month|year}/{key}.webp`,
`web_exports/{map}/trips/{trip-id}.webp`, and
`web_exports/{map}/animation/history.mp4`, with optional overview, as-of,
and custom ranges. `--output-dir` overrides the asset root; `--name` overrides
the canonical filename (custom exports are not catalog entries). The web
profile excludes category filters and diagnostic overlays to avoid publishing
incomplete or debug assets under canonical names.
