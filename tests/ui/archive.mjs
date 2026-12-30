// Run with Node 22.18+ (native TypeScript stripping).
import assert from "node:assert/strict";
import { getBoxLimits, parseSpatialCoverage, previewBox } from "../../discovery-atlas/frontend/src/archive/spatial-coverage.ts";
import { findVersionLinks, VERSION_OF_LABEL } from "../../discovery-atlas/frontend/src/archive/relations.ts";

const expected = { north: 45, east: -104, south: 40, west: -111 };
for (const box of ["45 -104 40 -111", previewBox("40 -111  45 -104")]) {
  assert.deepEqual(getBoxLimits(parseSpatialCoverage({ "@type": "GeoShape", box })), expected);
}
assert.equal(previewBox("bad bounds"), null);
assert.equal(previewBox("0 0 45 104"), "45 104 0 0");
const point = { "@type": "GeoCoordinates", latitude: 0, longitude: "0" };
assert.deepEqual(parseSpatialCoverage(point), { kind: "point", latitude: 0, longitude: 0 });
for (const missing of ["", "  ", null, undefined, false, "NaN"]) {
  assert.equal(parseSpatialCoverage({ ...point, latitude: missing }), null);
  assert.equal(parseSpatialCoverage({ ...point, longitude: missing }), null);
}
globalThis.location = new URL("https://repository.example");
const id = "1".repeat(32);
const prior = url => findVersionLinks([{ name: VERSION_OF_LABEL, url }]).versionOf;
assert.equal(prior(location.origin + "/resource-v2/" + id).resourceId, id);
assert.equal(prior("https://other.example/resource-v2/" + id).resourceId, null);
console.log("PASS archive bounds, missing points, zero coordinates and local version routing");
