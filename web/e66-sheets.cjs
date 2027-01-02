/* Generate the same full-scale comparison sheets as the E66 selector. */
"use strict";
const data = require("../docs/e66.json");
const draw = require("../docs/round-face.js");
const plates = Object.values(data.families);
function label(p) {
  const count = p.models.length;
  return p.models[0] + (count > 1 ? "  (+" + (count - 1) + ")" : "");
}
const sheets = {};
for (const arm of plates.filter((p) => p.side === "arm")) {
  for (const tool of plates.filter((p) => p.side === "tool")) {
    sheets[arm.id + "-" + tool.id] = draw(
      arm,
      tool,
      {
        arm: label(arm),
        tool: label(tool),
      },
      data,
    );
  }
}
if (require.main === module) process.stdout.write(JSON.stringify(sheets));
module.exports = sheets;
