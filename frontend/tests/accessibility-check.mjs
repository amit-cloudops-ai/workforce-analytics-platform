import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const read = path => readFile(join(root, path), "utf8");
const [html, css, app, accessibility, attrition, org, headcount, leave, funnel, risk] = await Promise.all([
  read("index.html"),
  read("css/app.css"),
  read("js/app.js"),
  read("js/accessibility.js"),
  read("js/attrition-table.js"),
  read("js/org-chart.js"),
  read("js/charts/headcount.js"),
  read("js/charts/leave.js"),
  read("js/charts/funnel.js"),
  read("js/charts/risk.js")
]);

assert.match(html, /<html lang="en">/);
assert.match(html, /name="viewport"/);
assert.match(html, /accessibility\.js/);
assert.match(css, /@media \(max-width: 390px\)/);
assert.match(css, /overflow-x: auto/);
assert.match(css, /:focus-visible/);
assert.match(css, /prefers-reduced-motion: reduce/);
assert.match(app, /id="main-content"/);
assert.match(app, /aria-current=/);
assert.match(accessibility, /sidebar\.inert = !open/);
assert.match(accessibility, /event\.key !== "Escape"/);
assert.match(accessibility, /setAttribute\("aria-label", label\)/);
assert.match(attrition, /aria-sort=/);
assert.match(attrition, /<caption/);
assert.match(org, /attr\("role", "button"\)/);
assert.match(org, /attr\("tabindex", 0\)/);
// The chart opens collapsed below the second level so the root is in view.
assert.match(org, /\(hierarchyRoot\.children \|\| \[\]\)\.forEach\(collapseAll\)/);
// Search moves the view once (scroll), not by panning and scrolling together.
assert.match(org, /svg\.call\(zoom\.transform, d3\.zoomIdentity\)/);
for (const source of [headcount, leave, funnel, risk]) {
  assert.match(source, /aria-label=/);
  assert.match(source, /chart-accessible-summary/);
  assert.match(source, /<details/);
  assert.match(source, /chart-data/);
}
console.log("WFA-033 accessibility source checks passed.");
