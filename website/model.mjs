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

// Accept the old map/view/period/key URLs as well as readable share links.
export function parseSelection(search) {
  const params = new URLSearchParams(search);
  const state = {map: params.get("map"), view: "calendar", period: "year", key: null};
  if (params.has("trip")) return {...state, view: "trips", key: params.get("trip")};
  if (params.has("month")) return {...state, period: "month", key: params.get("month")};
  if (params.has("year")) return {...state, key: params.get("year")};
  if (params.has("animation")) return {...state, view: "animation", key: params.get("animation")};
  if (params.has("overview")) return state;
  if (["trips", "animation"].includes(params.get("view"))) state.view = params.get("view");
  if (params.get("period") === "month") state.period = "month";
  state.key = params.get("key");
  return state;
}

export function selectionURL(href, state, view = state.view) {
  const url = new URL(href);
  for (const name of ["map", "view", "period", "key", "year", "month", "trip", "animation", "overview"]) {
    url.searchParams.delete(name);
  }
  url.searchParams.set("map", state.map);
  const parameter = view === "overview" ? "overview" : view === "trips" ? "trip" :
    view === "animation" ? "animation" : state.period;
  // Preserve the requested view even if a map does not exist in it yet.
  url.searchParams.set(parameter, view === "overview" ? "1" : state.key ?? "");
  return url;
}

export function historyEntries(region) {
  // Old month-in-review catalog entries must not appear as cumulative history.
  return entriesFor(region, "month").filter(entry => entry.mode === "cumulative")
    .sort((a, b) => a.key.localeCompare(b.key));
}

export function formatHistoryMonth(key) {
  if (!key) return "—";
  return new Intl.DateTimeFormat("en", {month: "long", year: "numeric", timeZone: "UTC"})
    .format(new Date(key + "-01T00:00:00Z"));
}
