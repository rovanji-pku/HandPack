/* Export the same poses as joint.html for the solid-interference check. */
"use strict";
const hp = require("../docs/geometry.js");
const db =
  require.main === module && process.argv[2] === "e66"
    ? require("../docs/e66.json")
    : require("../docs/r66.json");
const roles = ["key", "socket", "nut", "screw"];
const samples = Array.from({ length: 101 }, (_, i) => ({
  percent: i,
  poses: Object.fromEntries(roles.map((k) => [k, hp.stationPose(db, k, i / 100)])),
}));
if (require.main === module) process.stdout.write(JSON.stringify(samples));
module.exports = samples;
