# Historical trip catalog review

The named trip catalog includes the original Harz & Elbe entry and 45 new
provisional historical trips inferred from recorded first-visit dates. Each new
entry groups geographically related destinations on nearby dates (normally no
more than two days between consecutive recorded visits). All entries have
nonempty first-visit date ranges and use binary coloration and automatic PNG DPI.

These are **candidate trips**, not verified travel bookings or exact arrival and
departure dates. Review titles, dates, and groupings before publishing maps or
running the full batch. A date range may include incidental visits; a repeat
visit absent from first-visit data cannot be recovered. Iran was left for manual
review because the very dense 2021 history does not identify reliable trip
boundaries. Malta's current trip is not inferred before its recorded visits are
available.

List and inspect a trip:

```bash
python main.py --list-trips
python main.py --trip italy_microstates_2026 --summary
python main.py --trip italy_microstates_2026 --preview
```

Generate all local previews before exporting final high-resolution images:

```bash
python main.py --all-trips --preview
```

The 45 new entries comprise 18 Germany, 11 Europe and 16 US map configurations.
