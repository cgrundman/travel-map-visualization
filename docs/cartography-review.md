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
