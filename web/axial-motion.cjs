/* Drive the studio film and its interference check from the website's actual motion. */
"use strict";
const HP = require("../docs/geometry.js"),
  db = require("../docs/e66.json");
const fs = require("node:fs"),
  path = require("node:path");
const state = HP.initial(
  { e66: db, fit: {}, devices: [] },
  "?system=e66&arm=realman-rm75-b&hand=unitree-dex3-1-r",
);
if (state.unknown.length) throw Error("Missing plate");
const lerp = (x, a, b) => Math.min(1, Math.max(0, (x - a) / (b - a)));
const ease = (x) => x * x * (3 - 2 * x);
const count = 456;
const frames = Array.from({ length: count }, (_, i) => {
  const t = i / count;
  const a = Math.min(t, 1 - t);
  const release = lerp(a, 0.03, 0.24);
  const back = lerp(a, 0.24, 0.36);
  const open = lerp(a, 0.36, 0.472);
  // Stop the animation before nut removal. The arm-side face remains on the table.
  state.gap = 24 * (0.7 * release + 0.3 * ease(release)) + 31 * ease(back) + 23 * ease(open);
  const q = HP.axialMotion(state);
  return {
    frame: i + 1,
    phase: t,
    gap: state.gap,
    travel: q.travel,
    separation: q.lift * 2,
    nut: q.nut,
    spin: HP.axialPose(state, "M3x16_1").spin,
  };
});
if (require.main === module) {
  const dir = path.join(__dirname, "../build/e66");
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "motion.json"), JSON.stringify(frames));
  const samples = frames.map(({ travel, separation, spin }) =>
    [travel, separation, -spin / (2 * Math.PI)].map((v) => Math.round(v * 1000)),
  );
  fs.writeFileSync(
    path.join(__dirname, "../docs/media/e66-motion.json"),
    JSON.stringify({ fps: 60, scale: 1000, samples }) + "\n",
  );
}
module.exports = frames;
