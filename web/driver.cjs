/* Record the exact web transforms for physical verification. */
"use strict";
const HP = require("../docs/geometry.js"),
  e66 = require("../docs/e66.json"),
  assert = require("node:assert/strict");
const poses = [];
for (let driver = 1; driver <= 4; ++driver) {
  const state = HP.initial({ e66, fit: {}, devices: [] }, "?system=e66&gap=0");
  state.driver = driver;
  for (let n = 0; n <= 100; ++n) {
    state.amount = n / 100;
    const screw = HP.axialPose(state, "M3x16_" + driver);
    const key = HP.axialPose(state, "driver");
    assert.equal(screw.at[0], key.xyz[0]);
    assert.equal(screw.at[1], key.xyz[1]);
    const { rise, reset, travel } = HP.keyMotion(e66, state.amount, driver);
    assert(Math.abs((screw.spin * e66.pitch) / (2 * Math.PI) + travel) < 1e-8);
    assert(
      Math.abs(key.xyz[2] - screw.xyz[2] - e66.driver.headTop - e66.driver.engagement + rise) < 1e-8,
    );
    if (reset > 0 && reset < 60) assert(rise > e66.driver.engagement + 0.64);
    if (n === 0) assert.equal(travel, 0.125);
    if (n === 100) assert.equal(travel, 0);
    poses.push({ driver, n, key, screw, rise });
  }
}
if (require.main === module) process.stdout.write(JSON.stringify(poses));
module.exports = poses;
