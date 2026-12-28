import {test} from "node:test";
import assert from "node:assert/strict";
import {entriesFor, selectKey, periodYears, formatMonth, tripOptions, formatDuration, clampPan, zoomMap, parseSelection, selectionURL, historyEntries, formatHistoryMonth} from "./model.mjs";

const region = {entries: [
  {kind: "year", key: "2025", start: "2025-01-01"},
  {kind: "year", key: "2026", start: "2026-01-01"},
  {kind: "month", key: "2026-12", start: "2026-12-01"},
  {kind: "day", key: "2026-12-25", start: "2026-12-25"},
]};
test("calendar selections use published entries only and newest first", () => {
  const years = entriesFor(region, "year");
  assert.deepEqual(periodYears(years), ["2026", "2025"]);
  assert.equal(selectKey(years, null).key, "2026");
  assert.equal(selectKey(years, "2025").key, "2025");
  assert.equal(selectKey([], "2025"), null);
  assert.equal(formatMonth("2026-12"), "December");
});


test("trip options use only the selected region's published trips", () => {
  const local = {entries: [
    {kind: "trip", key: "old", title: "Berlin", start: "2021-09-25"},
    {kind: "trip", key: "new", title: "Harz & Elbe", start: "2026-11-21"},
    ...region.entries
  ]};
  assert.deepEqual(tripOptions(local), [{value: "new", label: "Harz & Elbe · 2026"},
                                       {value: "old", label: "Berlin · 2021"}]);
  assert.deepEqual(tripOptions(region), []);
});


test("video duration label is in minutes and seconds", () => {
  assert.equal(formatDuration(75.4), "1:15");
  assert.equal(formatDuration(9.8), "0:10");
  assert.equal(formatDuration(undefined), "");
});

test("cursor zoom preserves the anchor and clamps pan to the map bounds", () => {
  const dimensions = {width: 800, height: 600, imageWidth: 800, imageHeight: 600};
  const start = {scale: 1, x: 0, y: 0};
  const zoomed = zoomMap(start, 2, {x: 100, y: -50}, dimensions);
  assert.deepEqual(zoomed, {scale: 2, x: -100, y: 50});
  assert.deepEqual(clampPan({scale: 2, x: -1000, y: 1000}, dimensions), {scale: 2, x: -400, y: 300});
  assert.deepEqual(zoomMap(zoomed, 0, {x: 100, y: 50}, dimensions), start);
});

test("narrow maps stay centered when zoom is smaller than the viewport", () => {
  const dimensions = {width: 800, height: 600, imageWidth: 200, imageHeight: 600};
  assert.deepEqual(clampPan({scale: 2, x: 99, y: 99}, dimensions), {scale: 2, x: 0, y: 99});
});

test("readable and legacy map URLs round-trip the selected asset", () => {
  const parsed = parseSelection("?map=eu&month=2026-12");
  assert.deepEqual(parsed, {map: "eu", period: "month", key: "2026-12", view: "calendar"});
  assert.deepEqual(parseSelection("?map=eu&view=calendar&period=month&key=2026-12"), parsed);
  const url = selectionURL("https://example.test/atlas/?map=de&year=2025&view=calendar#map", parsed);
  assert.equal(url.href, "https://example.test/atlas/?map=eu&month=2026-12#map");
  assert.equal(parseSelection("?map=eu&trip=malta").key, "malta");
  assert.equal(parseSelection("?map=eu&animation=history").view, "animation");
  assert.equal(selectionURL(url, {map: "ir", key: "overview"}, "overview").search, "?map=ir&overview=1");
});

test("history slider shows only cumulative monthly frames in chronological order", () => {
  const local = {entries: [
    {kind: "month", key: "2026-12", mode: "cumulative"},
    {kind: "month", key: "2024-02", mode: "cumulative"},
    {kind: "month", key: "2025-01"},
    {kind: "year", key: "2026"},
  ]};
  assert.deepEqual(historyEntries(local).map(entry => entry.key), ["2024-02", "2026-12"]);
  assert.equal(formatHistoryMonth("2026-12"), "December 2026");
});
