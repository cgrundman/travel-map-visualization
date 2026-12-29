# Travel Atlas — development roadmap

Last reviewed: 2026-12-29

## Current baseline

- Travel Atlas v0.1.0 is published and accepted; keep the release and tag
  immutable. The public website changes only when a new release is explicitly
  deployed.
- Development continues on main. The repository cleanup is complete at
  537fe6f (Remove obsolete assets and legacy utilities).
- The public atlas contains month-end cumulative history, annual reviews,
  named trips and overview maps. Iran is aspirational and development-only.
- Maintain first-visit data in the map-specific locations.csv files and named
  trips in trips.json. Add/commit travel data as it becomes available; publish
  a batch of updates when ready.
- Preserve the current incremental cache and release archive. The cleanup
  changed the render fingerprints: the latest dry run identified 218 static
  assets needing regeneration. Defer that rebuild until the next approved
  candidate, and do not overwrite the v0.1.0 package.

## Workstream A — repeatable release workflow (planned, not implemented)

The numbers below refer to the originally proposed development sequence;
they are planning identifiers rather than fixed Git commit numbers.

| Planned commit | Scope | Acceptance criteria |
| --- | --- | --- |
| 100 | Document and simplify travel data updates | Explain updating first visits, adding new destinations and defining trips; demonstrate incremental dry run. |
| 101 | Release preparation | One command to plan and generate outdated static assets, validate inventory, stage a preview and verify a release candidate. Refuse incomplete or dirty-source packages. |
| 102 | Draft publishing | Prepare a versioned archive and checksum, verify the source commit/tag, and create a GitHub release draft without publishing it automatically. |
| 103 | Deployment and rollback | Explicitly deploy an approved published version; verify the deployment and support rollback to an existing published tag. |
| 104 | End-to-end release validation | Use a real next travel-data update to test cache reuse, visual review, candidate verification, draft publication, deployment and rollback readiness. |

Potential command names: make preview, make prepare-release, make
publish-release. The interface and implementation remain to be decided.
Preserve existing publishing modules and the static release profile; do not
duplicate the renderer or publish automatically on every commit.

An existing unvisited destination becoming visited should normally invalidate
only affected periods and overview/trip maps. Adding a new destination changes
the point inventory and regional denominator, so historical maps for that
region may also need to be rebuilt. Metadata, design assets and renderer
changes may invalidate more maps. Never bypass these checks to save render time.

## Workstream B — map-specific visual redesign

Use the Iran map as a design reference for the quality and cultural character
of its decorative overlay, not as a template to copy onto every other map.
Develop original, editable SVG overlays that complement each map's own
cartographic style. Keep overlay artwork secondary to geography, lettering,
markers and leader lines. Review at both preview and normal publication DPI.

| Map | Requested design work |
| --- | --- |
| Europe (eu) | Design a European-themed overlay. Redesign the top country-flag area so each icon is accompanied by its country name. Keep the existing flag identity and verify that names are legible, correctly aligned and not crowded. Update the title treatment. |
| United States (us) | Undertake a broader redesign with an original state icon system. Explore a revised region color palette, without committing to a palette until visual review. Fix regional and destination label placement/legibility, especially dense Northeast and Mid-Atlantic areas and insets. Develop a US-specific overlay and title. |
| Germany (de) | Keep the current underlying map design; create/refine a Germany-specific overlay and update the title. Avoid an unnecessary redesign of the flag or region system. |
| Iran (ir) | Retain the successful existing overlay as the stylistic reference. Update the title and check consistency with the other maps while preserving its aspirational-only identity. |

### Shared title system

- Develop map-specific titles, subtitles and typography that fit each map's
  design while maintaining a consistent visual hierarchy across the atlas.
- Preserve accurate date, year, trip and cumulative-history information in
  the relevant views. Do not imply recorded travel in Iran.
- Exact wording, color palette, US state icon motifs and decorative assets
  remain design decisions to review together, rather than settled choices.

### Visual review and acceptance

- Render a small representative set first: overview, annual review, trip and
  cumulative history where applicable; Iran only needs the aspirational
  overview for publication. Review inset maps as well.
- Use low-resolution previews for layout iteration, then verify readable
  labels at map-specific normal DPI. Keep manual preferred positions and
  grid-based collision handling; favor moving only conflicting labels.
- Ensure leader lines remain traceable to their map markers and do not cross
  other labels; keep unvisited and earlier-visited markers distinguishable.
- Preserve proportional region shading for history/overview and existing
  period-specific label semantics. Verify regional completion and flags
  continue to represent the correct visit state.
- Check title and flag-card spacing, borders, inset placement, overlay layers,
  text contrast, mobile/desktop viewer and full-resolution downloads.
- Store editable source assets in Git; keep generated full-resolution maps
  and caches ignored. Refresh only selected compressed README examples and
  approved release packages.

## Suggested next working order

1. Review the roadmap and decide the next workstream together. No new visual
   design or release-tool behavior is approved merely by this document.
2. Finish release workflow simplification before the next publication.
3. Establish shared title/overlay principles; iterate Germany and Europe
   individually, then tackle US state iconography, palette and labels; review
   all four titles and Iran's aspirational treatment.
4. Use targeted previews throughout development, with a full generation and
   validation pass only when a coherent release candidate is ready.
5. Update VERSION and CHANGELOG.md, package, review and explicitly deploy the
   next approved release. Do not change the live v0.1.0 deployment merely to
   test a design.

Repeat-visit tracking, elaborate automatic label placement and daily web publishing
remain lower-priority/deferred work.

## References

- [Publication workflow](atlas.md)
- [Release and rollback guide](releasing.md)
- [Cartography review and typography calibration](cartography-review.md)
- [Published Travel Atlas](https://cgrundman.github.io/travel-map-visualization/)
