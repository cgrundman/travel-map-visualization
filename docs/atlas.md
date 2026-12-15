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
