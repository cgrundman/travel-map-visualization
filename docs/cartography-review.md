# Destination typography and grid review

All four maps use nearest-free grid placement by default. Existing CSV label
coordinates remain preferred; `label_locked=true` prevents automatic movement.
Grid dimensions, padding, displacement and leader threshold are in physical
typographic points, not geographic degrees or raster pixels. The text's actual
measured bounding rectangle determines its occupied cells.

| Map | Cell width × height (pt) | Maximum displacement (pt) | Padding (pt) | Default PNG DPI |
| --- | --- | --- | --- | --- |
| Germany | 3 × 6 | 36 | 0.65 | 325 |
| Europe | 3 × 6 | 36 | 0.60 | 425 |
| United States | 3 × 6 | 36 | 0.65 | 350 |
| Iran | 3 × 6 | 40 | 0.60 | 350 |

Leader lines begin at 12 pt of displacement. Germany and Europe retain their
existing destination typography. US and Iran use explicitly configured 5.5 pt
DejaVu Sans with light lettering and a dark outline.

## Real-map diagnostic renders

Annual maps rendered with `--preview --label-debug` using the existing CSVs:

| Map | Year | Labels | Moved | Unresolved |
| --- | --- | ---: | ---: | ---: |
| Germany | 2025 | 90 | 20 | 0 |
| Europe | 2026 | 55 | 18 | 13 |
| United States | 2016 | 97 | 33 | 40 |
| Iran | 2021 | 127 | 73 | 11 |

Germany 2026 also rendered at 325 DPI (3256 × 3629 pixels), with 17 labels,
3 moved and no unresolved conflicts. Counts can vary with renderer/font metrics
and raster hinting. Unresolved labels are still rendered at their preferred
positions; the diagnostic marks them red and the console lists their names.

## Known limitations and recommended follow-up

* Europe: Luxembourg, Vatican City, San Marino and Monaco insets require more
  label space. Review inset extents and figure-space layout individually.
* US: dense Northeast and Mid-Atlantic destinations have long names; an enlarged
  regional inset or map-specific short display names may be needed.
* Iran: dense urban and historic destinations need local typography/position
  review. The grid alone does not guarantee a conflict-free map.
* Higher DPI improves raster legibility but does not add cartographic space.
  Do not simply increase DPI or allow arbitrary displacement to solve crowding.

Use `--label-placement manual` to compare with the original placement. Use
`--label-debug` only for local diagnostic renders; keep generated maps out of Git.

## Grid-derived typography calibration (commit 60)

The original table above records the commit 56 baseline. The new defaults are
selected from the 100 DPI annual calibration (baseline and 4/5/6 pt cell heights
with 70/80% glyph fill). The font size is now derived, not independently fixed.

| Map | Grid height × width (pt) | Glyph fill | Font size (pt) | Auto DPI |
| --- | --- | ---: | ---: | ---: |
| DE | 6 × 3 | 80% | 5.123 | 375 |
| EU | 5 × 2.5 | 70% | 3.735 | 500 |
| US | 4 × 2 | 70% | 2.988 | 600 (cap) |
| IR | 4 × 2 | 80% | 3.415 | 550 |

Germany retains substantial label size while reducing movement; the denser
US and Iran maps benefit from smaller text. Europe has a persistent microstate
inset limitation which smaller global typography alone does not solve. These
are initial map-specific defaults, not a proof of globally optimal placement.

All 28 calibration preview images rendered successfully (seven candidates for
four maps). Final conflict counts include both sides of any overlapping pair,
so they can exceed the unresolved-placement count.

| Map/year | Moved before → after | Unresolved before → after | Final conflicting labels before → after | Overlapping pairs before → after |
| --- | ---: | ---: | ---: | ---: |
| DE 2025 | 20 → 10 | 0 → 0 | 0 → 0 | 0 → 0 |
| EU 2026 | 18 → 14 | 13 → 12 | 13 → 12 | 0 → 0 |
| US 2016 | 33 → 44 | 40 → 8 | 62 → 17 | 182 → 17 |
| IR 2021 | 73 → 64 | 11 → 1 | 29 → 1 | 23 → 0 |

The US 600 DPI cap achieves about 13.62 pixels rather than the 14 px target
(the rounded uncapped requirement is 625 DPI). Europe’s remaining conflicts
are with boundaries/other protected obstacles rather than destination label
pairs, so an inset geometry review is a better next step than indiscriminately
shrinking fonts.

## Rendering profile (commit 62)

Germany 2025 at default 375 DPI: layers 5.275 s, layout 1.547 s, PNG export
10.662 s, total 17.518 s. All 90 labels rendered; 10 moved, 0 unresolved.
Measured on the development machine during verification; timings are not a
controlled benchmark or a speedup claim. PNG export includes rendering and
encoding and is the largest measured component. The 100 DPI German preview
with an inset override took about 10 s total in the same verification run.

## Expansion coordinate correction (commit 63)

Older saved inset-label positions were in main-map coordinates. For example,
Berdorf's label longitude was -11.076110, outside the Luxembourg inset.
Bastogne already used local geographic coordinates, explaining why it rendered.
The renderer now uses actual destination coordinates when the saved label
position is outside its inset. Valid local positions are preserved, and no CSV
coordinates are rewritten. The EU 2026 diagnostic preview shows 55 labels,
19 moved and two unresolved (Echternach and Saint Peter's Square), compared with
12 unresolved before the correction. Those remaining labels are visible but
require local cartographic tuning.

## European inset tuning (commit 65)

Luxembourg and Vatican City increase from 7.5% to 9.5% inset dimensions; the
adjacent Andorra, Monaco, Malta, San Marino and Vatican positions shift right
by 2% of the main axes width to preserve separation. Both larger insets use
1.25 × 4 pt grid cells, 87.5% glyph fill, 0.4 pt padding and 45 pt maximum
movement. The glyph height remains 3.5 pt (`4 × 0.875 = 5 × 0.7`), so the
font size and automatic 500 DPI output remain unchanged. The titles are moved
slightly upward to leave more room below them. No destination coordinates or
other map typography were changed.

The 100 DPI EU 2026 diagnostic preview has 55 labels, 20 moved and **zero
unresolved placements** (previously two). This is a targeted European inset
review, not a calibration of every inset or every travel year.

At 500 DPI, the commit 65 EU 2026 diagnostic also rendered all 55 labels with
zero unresolved placements (21 moved). The inset positions were visually
reviewed at preview resolution.

## Single-encoding PNG export (commit 67)

The previous pipeline encoded a full-size PNG, decoded it with Pillow, cropped
it, and encoded the final PNG. The new exporter draws to the Agg RGBA buffer,
crops using the same rounding convention, and encodes only the final image.
Compression settings are unchanged.

A paired export comparison on the same German 2025 figure at 375 DPI measured
10.235 s direct versus 13.364 s legacy (about 23.4% less export time). Direct
export was measured first; timings are a single local comparison, not a
multi-run benchmark. Both images were 3758 × 4187 pixels, exactly pixel-identical,
and 4,073,454 bytes. The optimization targets processing time, not file size.

## German and Alpine inset review (commit 68)

Germany's Hamburg and Berlin inset titles receive 0.75 pt warm outlines to
improve contrast on colored regions; their positions and font sizes are
unchanged. The 2021 Berlin and 2022 Hamburg stress previews retain zero
unresolved placements (14 and 36 labels respectively).

The Swiss inset increases from 14.5% to 19.5% and moves below the neighboring
Iceland/Montenegro frames. Its geographic extent is unchanged. The title moves
upward and a 1.75 × 4 pt grid with 87.5% glyph fill, 0.45 pt padding and 45 pt
maximum displacement keeps the existing 3.74 pt destination font. EU 2025
improves from four unresolved labels to zero (26 rendered labels, including
three Liechtenstein labels shown in both geographic insets). EU 2026 retains
zero unresolved at 100 DPI. Main map typography and 500 DPI remain unchanged.

## US destination and inset tuning (commit 69)

The main grid is refined to 1.5 × 3.5 pt cells at 80% glyph fill, preserving
the existing 2.8 pt glyph height. Maximum displacement rises to 60 pt, and
Washington DC uses a local 70 pt displacement limit, 0.45 pt padding and
10 pt leader threshold. Maggie L Walker NHS had an invalid saved label
coordinate in South America; its label anchor is reset to the existing
destination coordinate. No actual destination coordinates or dates change.

All eight inset titles use light cream text with a dark outline; the US Virgin
Islands and Northern Mariana Islands titles wrap over two lines. The latter's
spelling is corrected. The 100 DPI stress previews improve from seven to zero
unresolved labels (US 2015, 89 labels) and from six to zero (US 2016, 97 labels).
The US 2016 placement was also verified at 600 DPI before the final
title-only styling adjustment: 52 moved, zero unresolved. The final titles
were checked in the preview. Rendering resolution stays at 600 DPI.

## Tehran inset typography (commit 70)

Tehran uses a local 2.5 × 5 pt grid with 80% glyph fill, increasing its
destination font size by 25% while leaving the main map typography unchanged.
The 100 DPI Iran 2021 preview retains all 127 labels (65 moved, zero unresolved),
including nine labels within the Tehran inset. The map's default 550 DPI
remains unchanged.

The Alpine tuning from commit 68 also passes the full-resolution 500 DPI
EU 2025 stress render (26 labels, 12 moved, zero unresolved). These checks
cover selected dense travel years, rather than every possible date range.

## Annual year-in-review history (commit 71)

Annual views retain a separate earlier-first-visit mask; the date column remains
restricted to first visits in the chosen year. Earlier visits are markers, not
labels. Future and never-visited sites remain unvisited. Default annual regional
ratios distinguish current-year visits (1), previous-only visits (0.35), and
unvisited (0). Explicit coloration modes and trip/historical/standard filters
retain their existing behavior. EU annual maps use muted bronze, slate green
and charcoal respectively; historical flags are grayscale. Destination labels
retain the bright cream typography while country and expansion labels are
more subdued. Europe additionally gets a dated subtitle and map key.

## Collision-aware label leaders (commit 72)

After placement, leaders connect the actual site to the edge of its padded
label box. Direct and one-elbow routes are tested against final destination
and decorative label footprints, inset frames and previously drawn leaders.
Shorter routes are considered first; a line with no clear route is omitted
and its label name is included in the diagnostic report. A small dot marks
the actual destination for each drawn leader. The threshold is based on
actual anchor-to-label separation, including manual offsets, not just
automatic movement. Europe annual review uses a 5 pt threshold. Standard
placement and typography otherwise remain unchanged.

## Restore the original annual submap palette (commit 73)

Historical visit status is destination-only. A region with a first visit in
the selected year uses its assigned Submaps.Color in full; previous-only and
unvisited regions use the map's map_dark color. The same binary ratio controls
the insets and flags, restoring the original annual coloration. Background
regions and explicit coloration modes keep their existing behavior.

The EU review keeps the dated subtitle, muted country typography, prior-visit
and unvisited markers, and collision-aware leaders. Its map key now describes
the original per-region colors rather than the removed bronze/green scheme.
