import {isAspirational, entriesFor, selectKey, periodYears, formatMonth, formatRange, formatSize, tripOptions, formatDuration} from "./model.mjs";

const el = id => document.getElementById(id);
const query = new URLSearchParams(location.search);
const state = {
  map: query.get("map"), view: ["trips", "animation"].includes(query.get("view")) ? query.get("view") : "calendar",
  period: query.get("period") === "month" ? "month" : "year",
  key: query.get("key"), remembered: {},
};
let maps = [];

function setOptions(select, values, value, empty = "Not available") {
  select.replaceChildren();
  for (const option of values) select.add(new Option(option.label, option.value));
  if (!values.length) select.add(new Option(empty, ""));
  select.value = value ?? "";
  select.disabled = !values.length;
}

function updateURL(view = state.view) {
  const url = new URL(location.href);
  url.searchParams.set("map", state.map);
  url.searchParams.set("view", view);
  if (view === "overview") url.searchParams.delete("period");
  else url.searchParams.set("period", state.period);
  if (state.key) url.searchParams.set("key", state.key);
  else url.searchParams.delete("key");
  history.replaceState(null, "", url);
}

function resetVideo() {
  const video = el("map-video");
  video.onerror = null;
  video.onloadedmetadata = null;
  video.pause();
  video.hidden = true;
  if (video.hasAttribute("src")) {
    video.removeAttribute("src");
    video.load();
  }
  video.removeAttribute("poster");
}

function showStatus(message) {
  const image = el("map-image");
  image.onload = null;
  image.onerror = null;
  image.hidden = true;
  resetVideo();
  el("status").textContent = message;
  el("status").hidden = false;
  el("map-stage").setAttribute("aria-busy", "false");
}

function viewName() {
  if (state.view === "animation") return "Animated travel history";
  return state.view === "trips" ? "Trips" : state.period === "year" ? "Annual maps" : "Monthly maps";
}

function showEntry(region, entry) {
  el("region-name").textContent = region.name;
  const aspirational = isAspirational(region);
  el("map-title").textContent = aspirational ? "Aspirational destinations" : entry?.title ?? viewName();
  el("summary").hidden = !entry || aspirational;
  el("actions").hidden = !entry;
  el("asset-detail").textContent = "";
  if (!entry) {
    showStatus(aspirational ? "The aspirational overview has not been published yet." : state.view === "animation" ? "No animation has been published for this region." : state.view === "trips" ? "No trip maps have been published for this region." :
      "No " + (state.period === "year" ? "annual" : "monthly") + " maps have been published for this region.");
    return;
  }
  el("destination-label").textContent = state.view === "animation" ? "Recorded destinations" : "New destinations";
  el("destination-count").textContent = entry.new_destinations;
  el("date-range").textContent = formatRange(entry.start, entry.end);
  const asset = entry.asset;
  el("asset-detail").textContent = asset.width.toLocaleString() + " × " + asset.height.toLocaleString() + " px · " + formatSize(asset.bytes);
  el("open-full").href = asset.path;
  el("download").href = asset.path;
  el("download").download = asset.path.split("/").at(-1);
  if (entry.kind === "animation") {
    showVideo(region, entry);
    return;
  }
  resetVideo();
  el("open-full").textContent = "Open full size ↗";
  const image = el("map-image");
  image.alt = region.name + " — " + entry.title;
  image.width = asset.width;
  image.height = asset.height;
  image.hidden = true;
  el("status").hidden = false;
  el("status").textContent = "Loading map…";
  el("map-stage").setAttribute("aria-busy", "true");
  image.onload = () => {
    image.hidden = false;
    el("status").hidden = true;
    el("map-stage").setAttribute("aria-busy", "false");
  };
  image.onerror = () => showStatus("This map could not be loaded.");
  if (image.getAttribute("src") === asset.path && image.complete && image.naturalWidth) image.onload();
  else image.src = asset.path;
}

function showVideo(region, entry) {
  const image = el("map-image");
  image.onload = null;
  image.onerror = null;
  image.hidden = true;
  resetVideo();
  const asset = entry.asset;
  const video = el("map-video");
  el("open-full").textContent = "Open video ↗";
  el("asset-detail").textContent += " · " + formatDuration(asset.duration_seconds);
  const poster = entriesFor(region, "overview")[0];
  if (poster) video.poster = poster.asset.path;
  video.setAttribute("aria-label", region.name + " animated travel history");
  video.onerror = () => showStatus("This animation could not be loaded.");
  video.hidden = false;
  el("status").hidden = true;
  el("map-stage").setAttribute("aria-busy", "false");
  video.src = asset.path;
}

function renderCalendar(region) {
  const entries = entriesFor(region, state.period);
  const selected = selectKey(entries, state.key);
  state.key = selected?.key ?? null;
  const years = periodYears(entries);
  const year = state.key?.slice(0, 4);
  setOptions(el("year"), years.map(value => ({value, label: value})), year);
  el("month-field").hidden = state.period !== "month";
  if (state.period === "month") {
    const months = entries.filter(entry => entry.key.startsWith(year + "-"));
    setOptions(el("month"), months.map(entry => ({value: entry.key, label: formatMonth(entry.key)})), state.key);
  }
  document.querySelectorAll("[data-period]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.period === state.period)));
  showEntry(region, selected);
}

function renderTrips(region) {
  const selected = selectKey(entriesFor(region, "trip"), state.key);
  state.key = selected?.key ?? null;
  setOptions(el("trip"), tripOptions(region), state.key, "No published trips");
  showEntry(region, selected);
}

function render() {
  const region = maps.find(item => item.id === state.map);
  if (!region) return;
  const aspirational = isAspirational(region);
  el("view-nav").hidden = aspirational;
  el("aspirational-controls").hidden = !aspirational;
  if (aspirational) {
    for (const id of ["calendar-controls", "trip-controls", "animation-controls"]) el(id).hidden = true;
    const entry = selectKey(entriesFor(region, "overview"), "overview");
    state.key = entry?.key ?? null;
    showEntry(region, entry);
    updateURL("overview");
    return;
  }
  el("calendar-controls").hidden = state.view !== "calendar";
  el("trip-controls").hidden = state.view !== "trips";
  el("animation-controls").hidden = state.view !== "animation";
  document.querySelectorAll("[data-view]").forEach(button => button.setAttribute("aria-pressed", String(button.dataset.view === state.view)));
  if (state.view === "animation") {
    const entry = selectKey(entriesFor(region, "animation"), state.key);
    state.key = entry?.key ?? null;
    showEntry(region, entry);
  } else if (state.view === "trips") renderTrips(region);
  else renderCalendar(region);
  updateURL();
}

el("region").addEventListener("change", event => {
  state.map = event.target.value;
  state.key = null;
  state.remembered = {};
  render();
});
document.querySelectorAll("[data-period]").forEach(button => button.addEventListener("click", () => {
  if (state.period === button.dataset.period) return;
  const previousYear = state.key?.slice(0, 4);
  state.period = button.dataset.period;
  const region = maps.find(item => item.id === state.map);
  const entries = entriesFor(region, state.period);
  state.key = entries.find(entry => entry.key.slice(0, 4) === previousYear)?.key ?? null;
  render();
}));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => {
  if (state.view === button.dataset.view) return;
  state.remembered[state.view] = state.key;
  state.view = button.dataset.view;
  state.key = state.remembered[state.view] ?? null;
  render();
}));
el("trip").addEventListener("change", event => {
  state.key = event.target.value;
  render();
});
el("year").addEventListener("change", event => {
  const region = maps.find(item => item.id === state.map);
  state.key = entriesFor(region, state.period).find(entry => entry.key.slice(0, 4) === event.target.value)?.key;
  render();
});
el("month").addEventListener("change", event => {
  state.key = event.target.value;
  render();
});

async function init() {
  try {
    const response = await fetch("catalog.json");
    if (!response.ok) throw new Error("Missing catalog");
    const catalog = await response.json();
    if (catalog.schema_version !== 1 || !Array.isArray(catalog.maps)) throw new Error("Unsupported catalog");
    maps = catalog.maps;
    if (catalog.atlas_version) {
      el("atlas-version").textContent = "Atlas v" + catalog.atlas_version;
      el("atlas-version").hidden = false;
    }
    if (!maps.length) throw new Error("Empty catalog");
    const initial = maps.find(map => map.id === state.map)
      ?? maps.find(map => map.id === "eu") ?? maps[0];
    state.map = initial.id;
    setOptions(el("region"), maps.map(map => ({value: map.id, label: map.name + (isAspirational(map) ? " · Aspirational" : "")})), state.map);
    render();
  } catch {
    el("map-title").textContent = "Atlas unavailable";
    showStatus("The map catalog could not be loaded. Generate and stage the atlas before opening this page.");
  }
}
init();
