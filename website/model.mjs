export function isAspirational(region) {
  return region?.mode === "aspirational" || region?.id === "ir";
}

export function entriesFor(region, kind) {
  return (region?.entries ?? []).filter(entry => entry.kind === kind)
    .sort((a, b) => String(b.start ?? b.key).localeCompare(String(a.start ?? a.key)));
}

export function selectKey(entries, requested) {
  return entries.find(entry => entry.key === requested) ?? entries[0] ?? null;
}

export function periodYears(entries) {
  return [...new Set(entries.map(entry => entry.key.slice(0, 4)))].sort().reverse();
}

export function formatMonth(key) {
  return new Intl.DateTimeFormat("en", {month: "long", timeZone: "UTC"})
    .format(new Date(key + "-01T00:00:00Z"));
}

export function formatRange(start, end) {
  if (!start) return "—";
  const fmt = new Intl.DateTimeFormat("en", {day: "numeric", month: "short", year: "numeric", timeZone: "UTC"});
  const first = fmt.format(new Date(start + "T00:00:00Z"));
  return start === end || !end ? first : first + " – " + fmt.format(new Date(end + "T00:00:00Z"));
}

export function formatSize(bytes) {
  return bytes >= 1e6 ? (bytes / 1e6).toFixed(2) + " MB" : Math.round(bytes / 1000) + " kB";
}


export function tripOptions(region) {
  return entriesFor(region, "trip").map(entry => ({
    value: entry.key, label: entry.title + " · " + entry.start.slice(0, 4)
  }));
}


export function formatDuration(seconds) {
  if (!Number.isFinite(seconds)) return "";
  const rounded = Math.round(seconds);
  return Math.floor(rounded / 60) + ":" + String(rounded % 60).padStart(2, "0");
}
