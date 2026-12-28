import {test} from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

class Element {
  constructor() { this.hidden = false; this.value = ""; this.options = []; this.attributes = {}; this.events = {}; this.style = {}; this.clientWidth = this.offsetWidth = 800;
    this.clientHeight = this.offsetHeight = 600; this.parentElement = {hidden: false};
    const classes = new Set();
    this.classList = {contains: name => classes.has(name),
      toggle: (name, enabled) => enabled ? classes.add(name) : classes.delete(name)}; }
  replaceChildren() { this.options = []; }
  add(option) { this.options.push(option); }
  setAttribute(name, value) { this.attributes[name] = value; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  hasAttribute(name) { return name in this.attributes; }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener(name, callback) { this.events[name] = callback; }
  emit(name) { this.events[name]?.({target: this}); }
  set src(value) {
    this.setAttribute("src", value);
    if (this.deferLoad) { this.complete = false; this.naturalWidth = 0; return; }
    this.finishLoad();
  }
  finishLoad() { this.complete = true; this.naturalWidth = 100; this.onload?.(); }
  get src() { return this.getAttribute("src"); }
  pause() { this.paused = true; }
  load() {}
  focus() {}
}

test("calendar, trip and animation selections use the catalog and update the viewer", async () => {
  const elements = new Map(), get = id => {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  };
  const views = ["calendar", "trips", "animation"].map(view => Object.assign(new Element(), {dataset: {view}}));
  const periods = ["year", "month"].map(period => Object.assign(new Element(), {dataset: {period}}));
  globalThis.document = {getElementById: get, querySelectorAll: selector => selector === "[data-view]" ? views : periods, addEventListener() {}, body: new Element()};
  globalThis.location = {search: "?map=eu&key=2026", href: "https://example.test/?map=eu&key=2026"};
  const updateLocation = url => { globalThis.location.href = url.href; globalThis.location.search = url.search; };
  const historyCalls = [];
  globalThis.history = {replaceState: (_state, _title, url) => updateLocation(url),
    pushState: (_state, _title, url) => { historyCalls.push(url.href); updateLocation(url); }};
  const windowEvents = {};
  globalThis.window = {addEventListener: (name, callback) => { windowEvents[name] = callback; }};
  globalThis.Option = class { constructor(label, value) { this.label = label; this.value = value; }};
  const mapEntry = (kind, key, title, start, end, format="webp") => ({
    kind, key, title, start, end, new_destinations: 4,
    asset: {width: 800, height: 600, bytes: 700000, path: kind + "/" + key + "." + format,
            format, duration_seconds: 18},
  });
  const catalog = {schema_version: 1, atlas_version: "0.1.0", maps: [
    {id: "eu", name: "Europe", entries: [
      mapEntry("year", "2026", "2026 · Year in review", "2026-01-01", "2026-12-31"),
      {...mapEntry("month", "2026-12", "December", "2026-12-01", "2026-12-31"),
        mode: "cumulative", visited_destinations: 12, total_destinations: 30},
      {...mapEntry("month", "2025-03", "March 2025", "2025-03-01", "2025-03-31"),
        mode: "cumulative", visited_destinations: 4, total_destinations: 30},
      mapEntry("month", "2024-01", "Old period review", "2024-01-01", "2024-01-31"),
      mapEntry("trip", "malta", "Malta", "2026-12-22", "2026-12-31"),
      mapEntry("animation", "history", "Animated travel history", "2021-01-01", "2026-12-31", "mp4"),
    ]},
    {id: "de", name: "Germany", entries: []},
    {id: "ir", name: "Iran", mode: "aspirational", entries: [
      mapEntry("overview", "overview", "Aspirational destinations", null, null),
      mapEntry("year", "2021", "Stale simulated history", "2021-01-01", "2021-12-31"),
    ]},
  ]};
  globalThis.fetch = async () => ({ok: true, json: async () => catalog});
  let code = await readFile(new URL("./app.js", import.meta.url), "utf8");
  code = code.replace("./model.mjs", new URL("./model.mjs", import.meta.url).href);
  await import("data:text/javascript;base64," + Buffer.from(code).toString("base64"));
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(get("map-title").textContent, "2026 · Year in review");
  assert.equal(get("map-image").hidden, false);
  assert.equal(get("map-tools").hidden, false);
  get("zoom-in").emit("click");
  assert.equal(get("zoom-level").textContent, "150%");
  get("zoom-reset").emit("click");
  assert.equal(get("zoom-level").textContent, "100%");
  get("fullscreen").emit("click");
  assert.equal(get("fullscreen").getAttribute("aria-pressed"), "true");
  get("fullscreen").emit("click");
  assert.equal(get("fullscreen").getAttribute("aria-pressed"), "false");
  assert.equal(get("atlas-version").textContent, "Atlas v0.1.0");
  periods[1].emit("click");
  assert.equal(get("map-title").textContent, "December");
  assert.equal(get("month-timeline").hidden, false);
  assert.equal(get("year-field").hidden, true);
  assert.equal(get("timeline-slider").max, "1");
  assert.equal(get("timeline-slider").value, "1");
  assert.equal(get("destination-count").textContent, "12 / 30");
  assert.equal(get("history-percent").textContent, "40.0%");
  const originalSetTimeout = globalThis.setTimeout, originalClearTimeout = globalThis.clearTimeout;
  let timer = null;
  try {
    globalThis.setTimeout = callback => { timer = callback; return 123; };
    globalThis.clearTimeout = () => { timer = null; };
    get("zoom-in").emit("click");
    get("map-image").deferLoad = true;
    get("timeline-play").emit("click");
    assert.equal(get("map-title").textContent, "March 2025");
    assert.equal(get("timeline-play").textContent, "Pause");
    assert.equal(get("timeline-slider").value, "0");
    assert.equal(timer, null, "wait for the actual frame to load");
    get("map-image").finishLoad();
    assert.equal(get("zoom-level").textContent, "150%", "preserve zoom between monthly frames");
    assert.equal(typeof timer, "function");
    get("map-image").deferLoad = false;
    timer();
    assert.equal(get("map-title").textContent, "December");
    assert.equal(get("timeline-play").textContent, "Play", "stop at the last frame");
    assert.equal(timer, null);
  } finally {
    globalThis.setTimeout = originalSetTimeout;
    globalThis.clearTimeout = originalClearTimeout;
  }
  get("timeline-slider").value = "0";
  get("timeline-slider").emit("input");
  assert.equal(get("map-title").textContent, "March 2025");
  get("timeline-slider").value = "1";
  get("timeline-slider").emit("input");
  assert.equal(get("map-title").textContent, "December");
  views[1].emit("click");
  assert.equal(get("map-title").textContent, "Malta");
  assert.equal(get("trip").value, "malta");
  assert.equal(get("month-timeline").hidden, true);
  assert.equal(get("history-completion").hidden, true);
  views[2].emit("click");
  assert.equal(get("map-video").hidden, false);
  assert.equal(get("map-video").src, "animation/history.mp4");
  assert.equal(get("map-image").hidden, true);
  assert.equal(get("map-tools").hidden, true);
  assert.equal(get("destination-label").textContent, "Recorded destinations");
  assert.match(globalThis.location.href, /animation=history/);
  views[0].emit("click");
  assert.equal(get("map-title").textContent, "December");
  assert.equal(get("map-video").hidden, true);
  assert.equal(get("map-video").paused, true);
  get("region").value = "de";
  get("region").emit("change");
  assert.match(get("status").textContent, /No monthly maps/);
  assert.equal(get("actions").hidden, true);
  get("region").value = "ir";
  get("region").emit("change");
  assert.equal(get("map-title").textContent, "Aspirational destinations");
  assert.equal(get("map-image").src, "overview/overview.webp");
  assert.equal(get("view-nav").hidden, true);
  assert.equal(get("summary").hidden, true);
  assert.equal(get("calendar-controls").hidden, true);
  assert.equal(get("trip-controls").hidden, true);
  assert.equal(get("animation-controls").hidden, true);
  assert.equal(get("aspirational-controls").hidden, false);
  assert.match(globalThis.location.href, /overview=1/);
  get("region").value = "eu";
  get("region").emit("change");
  assert.equal(get("view-nav").hidden, false);
  assert.equal(get("aspirational-controls").hidden, true);
  assert.equal(get("summary").hidden, false);
  assert.equal(get("map-title").textContent, "December");
  assert.match(globalThis.location.href, /month=2026-12/);
  assert.ok(historyCalls.length > 0);
  updateLocation(new URL("https://example.test/?map=eu&trip=malta"));
  windowEvents.popstate();
  assert.equal(get("map-title").textContent, "Malta");
  assert.equal(get("trip").value, "malta");
});
