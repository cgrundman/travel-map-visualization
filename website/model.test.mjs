import {test} from "node:test";
import assert from "node:assert/strict";
import {entriesFor, selectKey, periodYears, formatMonth} from "./model.mjs";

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
