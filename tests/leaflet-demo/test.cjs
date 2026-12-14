// Logic checks with a Leaflet fake; not proof of browser rendering.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const elements = {};
for (const id of ["status", "fit", "visible", "details"]) {
  elements[id] = { textContent: "", handlers: {}, addEventListener(type, fn) { this.handlers[type] = fn; } };
}
const document = { getElementById: id => elements[id], createElement: () => ({ textContent: "" }) };
let supplied, options, fits = 0, added = 0, removed = 0;
const map = { fitBounds(bounds) { assert.deepEqual(Array.from(bounds[0]), [38.88, -77.06]); fits++; }, removeLayer() { removed++; } };
const layer = { addTo() { assert(fits > 0, "Initialize map view before adding vectors"); added++; return this; } };
const L = {
  version: "1.9.4", map: () => map,
  geoJSON(data, config) { supplied = data; options = config; return layer; },
  rectangle: () => ({ addTo() { assert(fits > 0, "Initialize map view before adding ROI"); } }),
};
const source = fs.readFileSync("demo.js", "utf8");
vm.runInNewContext(source, { document, L });
assert.equal(supplied.features.length, 2);
assert.equal(supplied.features[0].geometry.coordinates.length, 2);
assert.equal(supplied.features[1].geometry.type, "MultiPolygon");
assert.equal(options.style(supplied.features[0]).fillRule, "evenodd");
let click;
options.onEachFeature(supplied.features[0], { bindPopup(node) { assert.equal(node.textContent, supplied.features[0].properties.name); }, on(type, fn) { click = fn; } });
click(); assert.match(elements.details.textContent, /Synthetic/);
elements.fit.handlers.click(); assert.equal(fits, 2);
elements.visible.handlers.change({ target: { checked: false } }); assert.equal(removed, 1);
elements.visible.handlers.change({ target: { checked: true } }); assert.equal(added, 2);
assert.match(elements.status.textContent, /2 synthetic features loaded/);
vm.runInNewContext(source, { document });
assert.match(elements.status.textContent, /Leaflet unavailable/);
assert(!source.includes("tileLayer"));
assert(!source.includes("fetch("));
assert(!source.includes("innerHTML"));
console.log("Synthetic polygon data, holes/multipart, controls, safe popup and missing-assets handling: PASS");
