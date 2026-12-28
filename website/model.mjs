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

// Coordinates are CSS pixels relative to the center of the fitted map.
export function clampPan(transform, dimensions) {
  const x = Math.max(0, (dimensions.imageWidth * transform.scale - dimensions.width) / 2);
  const y = Math.max(0, (dimensions.imageHeight * transform.scale - dimensions.height) / 2);
  return {...transform, x: Math.max(-x, Math.min(x, transform.x)),
          y: Math.max(-y, Math.min(y, transform.y))};
}

export function zoomMap(transform, nextScale, anchor, dimensions) {
  const scale = Math.max(1, Math.min(8, nextScale));
  if (scale === 1) return {scale, x: 0, y: 0};
  const ratio = scale / transform.scale;
  return clampPan({scale, x: anchor.x - (anchor.x - transform.x) * ratio,
                   y: anchor.y - (anchor.y - transform.y) * ratio}, dimensions);
}
