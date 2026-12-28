import {isAspirational, entriesFor, selectKey, periodYears, formatRange, formatSize, tripOptions, formatDuration, clampPan, zoomMap, parseSelection, selectionURL, historyEntries, formatHistoryMonth} from "./model.mjs";

const el = id => document.getElementById(id);
const state = {...parseSelection(location.search), remembered: {}};
let maps = [];
let timelineEntries = [], playing = false, playbackTimer = null, frameReady = false;
let displayedFrame = null;
const FRAME_DELAY = 1200;

function stopPlayback() {
  playing = false;
  clearTimeout(playbackTimer);
  playbackTimer = null;
  el("timeline-play").textContent = "Play";
  el("timeline-play").setAttribute("aria-label", "Play history");
  el("timeline-play").setAttribute("aria-pressed", "false");
}

function timelineIndex() {
  return timelineEntries.findIndex(entry => entry.key === state.key);
}

function showTimeline(entries, selected) {
  timelineEntries = entries;
  const index = Math.max(0, entries.findIndex(entry => entry.key === selected?.key));
  el("month-timeline").hidden = !entries.length;
  const slider = el("timeline-slider");
  slider.max = String(Math.max(0, entries.length - 1));
  slider.value = String(index);
  slider.disabled = entries.length < 2;
  slider.setAttribute("aria-valuetext", formatHistoryMonth(selected?.key));
  el("timeline-date").textContent = formatHistoryMonth(selected?.key);
  el("timeline-first").textContent = formatHistoryMonth(entries[0]?.key);
  el("timeline-last").textContent = formatHistoryMonth(entries.at(-1)?.key);
  el("timeline-prev").disabled = index <= 0;
  el("timeline-next").disabled = index >= entries.length - 1;
  el("timeline-play").disabled = entries.length < 2;
}

function moveTimeline(index, mode = "replace") {
  const entry = timelineEntries[index];
  if (!entry || entry.key === state.key) return;
  state.key = entry.key;
  render(mode);
}

function schedulePlayback() {
  clearTimeout(playbackTimer);
  playbackTimer = null;
  if (!playing || !frameReady) return;
  const index = timelineIndex();
  if (index < 0 || index >= timelineEntries.length - 1) {
    stopPlayback();
    return;
  }
  // Start the delay after the actual image loads; slow requests never skip frames.
  playbackTimer = setTimeout(() => {
    if (playing && timelineIndex() === index) moveTimeline(index + 1);
  }, FRAME_DELAY);
}

el("timeline-slider").addEventListener("input", event => {
  stopPlayback();
  moveTimeline(Number(event.target.value));
});
el("timeline-prev").addEventListener("click", () => {
  stopPlayback();
  moveTimeline(timelineIndex() - 1, "push");
});
el("timeline-next").addEventListener("click", () => {
  stopPlayback();
  moveTimeline(timelineIndex() + 1, "push");
});
el("timeline-play").addEventListener("click", () => {
  if (playing) { stopPlayback(); return; }
  if (timelineEntries.length < 2) return;
  playing = true;
  el("timeline-play").textContent = "Pause";
  el("timeline-play").setAttribute("aria-label", "Pause history");
  el("timeline-play").setAttribute("aria-pressed", "true");
  if (timelineIndex() === timelineEntries.length - 1) moveTimeline(0);
  else schedulePlayback();
});
const viewport = el("map-viewport"), image = el("map-image");
let transform = {scale: 1, x: 0, y: 0};
let drag = null;

function dimensions() {
  return {width: viewport.clientWidth, height: viewport.clientHeight,
          imageWidth: image.offsetWidth, imageHeight: image.offsetHeight};
}

function paintTransform() {
  image.style.transform = "translate(" + transform.x + "px, " + transform.y + "px) scale(" + transform.scale + ")";
  viewport.classList.toggle("zoomed", transform.scale > 1);
  el("zoom-level").textContent = Math.round(transform.scale * 100) + "%";
  el("zoom-out").disabled = transform.scale <= 1;
  el("zoom-in").disabled = transform.scale >= 8;
}

function resetZoom() {
  transform = {scale: 1, x: 0, y: 0};
  drag = null;
  paintTransform();
}

function showMapTools(visible) {
  viewport.hidden = !visible;
  el("map-tools").hidden = !visible && !viewer.classList.contains("expanded") && document.fullscreenElement !== viewer;
  el("zoom-in").parentElement.hidden = !visible;
  el("map-hint").hidden = !visible;
  if (!visible) resetZoom();
}

function zoom(scale, anchor = {x: 0, y: 0}) {
  transform = zoomMap(transform, scale, anchor, dimensions());
  paintTransform();
}

function pan(dx, dy) {
  transform = clampPan({...transform, x: transform.x + dx, y: transform.y + dy}, dimensions());
  paintTransform();
}

el("zoom-in").addEventListener("click", () => zoom(transform.scale * 1.5));
el("zoom-out").addEventListener("click", () => zoom(transform.scale / 1.5));
el("zoom-reset").addEventListener("click", resetZoom);
viewport.addEventListener("wheel", event => {
  // Leave ordinary page scrolling alone until the viewer is focused.
  if (document.activeElement !== viewport && !event.ctrlKey && !event.metaKey) return;
  event.preventDefault();
  const box = viewport.getBoundingClientRect();
  const anchor = {x: event.clientX - box.left - box.width / 2, y: event.clientY - box.top - box.height / 2};
  zoom(transform.scale * Math.exp(-Math.max(-120, Math.min(120, event.deltaY)) * 0.003), anchor);
}, {passive: false});
viewport.addEventListener("pointerdown", event => {
  if (transform.scale <= 1 || !event.isPrimary || event.button !== 0) return;
  drag = {id: event.pointerId, x: event.clientX, y: event.clientY};
  viewport.setPointerCapture(event.pointerId);
  event.preventDefault();
  viewport.focus({preventScroll: true});
});
viewport.addEventListener("pointermove", event => {
  if (!drag || drag.id !== event.pointerId) return;
  pan(event.clientX - drag.x, event.clientY - drag.y);
  drag.x = event.clientX; drag.y = event.clientY;
});
for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
  viewport.addEventListener(name, () => { drag = null; });
}
viewport.addEventListener("keydown", event => {
  const moves = {ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60]};
  if (event.key === "+" || event.key === "=") zoom(transform.scale * 1.5);
  else if (event.key === "-") zoom(transform.scale / 1.5);
  else if (event.key === "0") resetZoom();
  else if (moves[event.key] && transform.scale > 1) pan(...moves[event.key]);
  else return;
  event.preventDefault();
});

const viewer = el("viewer");
function syncFullscreen(expanded = Boolean(document.fullscreenElement === viewer)) {
  el("fullscreen").setAttribute("aria-pressed", String(expanded));
  el("fullscreen").textContent = expanded ? "Exit fullscreen" : "Fullscreen";
  resetZoom();
}

function fallbackFullscreen(expanded) {
  viewer.classList.toggle("expanded", expanded);
  document.body.classList.toggle("viewer-expanded", expanded);
  syncFullscreen(expanded);
  el("fullscreen").focus({preventScroll: true});
}

el("fullscreen").addEventListener("click", async () => {
  if (document.fullscreenElement === viewer) await document.exitFullscreen();
  else if (viewer.classList.contains("expanded")) fallbackFullscreen(false);
  else if (viewer.requestFullscreen) {
    try { await viewer.requestFullscreen(); }
    catch { fallbackFullscreen(true); }
  } else fallbackFullscreen(true);
});
document.addEventListener("fullscreenchange", () => syncFullscreen());
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && viewer.classList.contains("expanded")) fallbackFullscreen(false);
});
if (typeof ResizeObserver !== "undefined") {
  new ResizeObserver(() => {
    transform = clampPan(transform, dimensions());
    paintTransform();
  }).observe(viewport);
}

function setOptions(select, values, value, empty = "Not available") {
  select.replaceChildren();
  for (const option of values) select.add(new Option(option.label, option.value));
  if (!values.length) select.add(new Option(empty, ""));
  select.value = value ?? "";
  select.disabled = !values.length;
}

function updateURL(view = state.view, mode = "replace") {
  const url = selectionURL(location.href, state, view);
  if (location.href !== url.href) {
    if (mode === "push") history.pushState(null, "", url);
    else history.replaceState(null, "", url);
  }
  el("share-url").value = url.href;
  el("share-url").hidden = true;
  el("share-feedback").textContent = "";
}

el("copy-link").addEventListener("click", async () => {
  const url = location.href;
  try {
    await navigator.clipboard.writeText(url);
    if (location.href === url) el("share-feedback").textContent = "Link copied.";
  } catch {
    const field = el("share-url");
    field.hidden = false;
    field.focus();
    field.select();
    el("share-feedback").textContent = "Copy the selected link.";
  }
});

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
  stopPlayback();
  frameReady = false;
  displayedFrame = null;
  const image = el("map-image");
  image.onload = null;
  image.onerror = null;
  image.hidden = true;
  image.removeAttribute("src");
  showMapTools(false);
  resetVideo();
  el("status").textContent = message;
  el("status").classList.toggle("loading-frame", false);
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
  frameReady = false;
  const cumulative = entry?.kind === "month" && entry.mode === "cumulative";
  el("history-new").hidden = !cumulative;
  el("history-completion").hidden = !cumulative;
  el("period-label").textContent = cumulative ? "As of" : "Period";
  if (!entry) {
    showStatus(aspirational ? "The aspirational overview has not been published yet." : state.view === "animation" ? "No animation has been published for this region." : state.view === "trips" ? "No trip maps have been published for this region." :
      "No " + (state.period === "year" ? "annual" : "monthly") + " maps have been published for this region.");
    return;
  }
  if (cumulative) {
    const total = entry.total_destinations;
    const visited = entry.visited_destinations;
    const percent = total > 0 ? 100 * visited / total : 0;
    el("destination-label").textContent = "Visited destinations";
    el("destination-count").textContent = visited + " / " + total;
    el("history-new-count").textContent = entry.new_destinations;
    el("history-percent").textContent = percent.toFixed(1) + "%";
    el("history-progress").value = percent;
  } else {
    el("destination-label").textContent = state.view === "animation" ? "Recorded destinations" : "New destinations";
    el("destination-count").textContent = entry.new_destinations;
  }
  el("date-range").textContent = cumulative ? formatRange(entry.end, entry.end) : formatRange(entry.start, entry.end);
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
  image.decoding = "async";
  image.alt = region.name + " — " + entry.title;
  const sameTimeline = cumulative && displayedFrame?.region === region.id &&
    displayedFrame.kind === "month" && !image.hidden;
  image.width = asset.width;
  image.height = asset.height;
  // Keep the viewport, zoom and pan during successive frames rather than
  // collapsing the page to a loading placeholder for each month.
  if (!sameTimeline) {
    image.hidden = true;
    showMapTools(false);
  }
  el("status").classList.toggle("loading-frame", sameTimeline);
  el("status").hidden = false;
  el("status").textContent = sameTimeline ? "Loading next map…" : "Loading map…";
  el("map-stage").setAttribute("aria-busy", "true");
  image.onload = () => {
    image.hidden = false;
    showMapTools(true);
    if (!sameTimeline) resetZoom();
    else {
      transform = clampPan(transform, dimensions());
      paintTransform();
    }
    displayedFrame = {region: region.id, kind: entry.kind};
    frameReady = true;
    el("status").hidden = true;
    el("status").classList.toggle("loading-frame", false);
    el("map-stage").setAttribute("aria-busy", "false");
    schedulePlayback();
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
  image.removeAttribute("src");
  showMapTools(false);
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

function calendarEntries(region) {
  return state.period === "month" ? historyEntries(region).slice().reverse() : entriesFor(region, "year");
}

function renderCalendar(region) {
  const entries = calendarEntries(region);
  const selected = selectKey(entries, state.key);
  state.key = selected?.key ?? null;
  const monthly = state.period === "month";
  el("year-field").hidden = monthly;
  el("history-note").hidden = !monthly;
  if (monthly) showTimeline(historyEntries(region), selected);
  else {
    const years = periodYears(entries);
    setOptions(el("year"), years.map(value => ({value, label: value})), state.key);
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

function render(mode = "replace") {
  const region = maps.find(item => item.id === state.map);
  if (!region) return;
  const aspirational = isAspirational(region);
  if (aspirational || state.view !== "calendar" || state.period !== "month") {
    stopPlayback();
    el("month-timeline").hidden = true;
    timelineEntries = [];
  }
  el("view-nav").hidden = aspirational;
  el("aspirational-controls").hidden = !aspirational;
  if (aspirational) {
    for (const id of ["calendar-controls", "trip-controls", "animation-controls"]) el(id).hidden = true;
    const entry = selectKey(entriesFor(region, "overview"), "overview");
    state.key = entry?.key ?? null;
    showEntry(region, entry);
    updateURL("overview", mode);
    return;
  }
  el("calendar-controls").hidden = state.view !== "calendar";
  el("trip-controls").hidden = state.view !== "trips";
  el("animation-controls").hidden = state.view !== "animation";
  const animationAvailable = maps.some(map => !isAspirational(map) && entriesFor(map, "animation").length);
  document.querySelectorAll("[data-view]").forEach(button => {
    button.setAttribute("aria-pressed", String(button.dataset.view === state.view));
    if (button.dataset.view === "animation") {
      button.hidden = !animationAvailable;
      button.disabled = !entriesFor(region, "animation").length;
    }
  });
  if (state.view === "animation") {
    const entry = selectKey(entriesFor(region, "animation"), state.key);
    state.key = entry?.key ?? null;
    showEntry(region, entry);
  } else if (state.view === "trips") renderTrips(region);
  else renderCalendar(region);
  updateURL(state.view, mode);
}

el("region").addEventListener("change", event => {
  stopPlayback();
  state.map = event.target.value;
  state.key = null;
  state.remembered = {};
  render("push");
});
document.querySelectorAll("[data-period]").forEach(button => button.addEventListener("click", () => {
  if (state.period === button.dataset.period) return;
  stopPlayback();
  const previousYear = state.key?.slice(0, 4);
  state.period = button.dataset.period;
  const region = maps.find(item => item.id === state.map);
  const entries = calendarEntries(region);
  state.key = entries.find(entry => entry.key.slice(0, 4) === previousYear)?.key ?? null;
  render("push");
}));
document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => {
  if (state.view === button.dataset.view) return;
  stopPlayback();
  state.remembered[state.view] = state.key;
  state.view = button.dataset.view;
  state.key = state.remembered[state.view] ?? null;
  render("push");
}));
el("trip").addEventListener("change", event => {
  state.key = event.target.value;
  render("push");
});
el("year").addEventListener("change", event => {
  const region = maps.find(item => item.id === state.map);
  state.key = entriesFor(region, state.period).find(entry => entry.key.slice(0, 4) === event.target.value)?.key;
  render("push");
});

window.addEventListener("popstate", () => {
  stopPlayback();
  if (!maps.length) return;
  Object.assign(state, parseSelection(location.search), {remembered: {}});
  const region = maps.find(item => item.id === state.map) ?? maps.find(item => item.id === "eu") ?? maps[0];
  state.map = region.id;
  el("region").value = state.map;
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
