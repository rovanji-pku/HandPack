/* R66 device-side comparison, in millimetres. Plate coordinates already include clocking. */
"use strict";
function roundSheet(arm, tool, names, db) {
  const out = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
    '<rect width="210" height="297" fill="white"/><g fill="#173949" font-family="Arial, sans-serif" font-size="3.35">',
  ];
  const n = (v) => Number(v.toFixed(4));
  const text = (x, y, s, size = 3.35, weight = 400) =>
    out.push(
      `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}">${String(s).replaceAll("&", "&amp;").replaceAll("<", "&lt;")}</text>`,
    );
  const line = (x, y, u, v, w = 0.15, c = "#829699") =>
    out.push(
      `<path d="M${n(x)} ${n(y)}L${n(u)} ${n(v)}" stroke="${c}" stroke-width="${w}" fill="none"/>`,
    );
  const circle = (x, y, r, c = "#183c4b", dash = "") =>
    out.push(
      `<circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" stroke="${c}" stroke-width=".19" fill="none" ${dash}/>`,
    );
  const mark = (x, y, r, c) => {
    circle(x, y, r, c);
    line(x - r - 0.8, y, x + r + 0.8, y, 0.12, c);
    line(x, y - r - 0.8, x, y + r + 0.8, 0.12, c);
  };
  const teal = "#007466",
    amber = "#b05c22",
    dash = 'stroke-dasharray="1.3 1"';
  text(12, 14, "HandPack   /   R66    •    " + arm.id + "   +   " + tool.id, 5.8, 700);
  text(
    12,
    21,
    "Device faces    /    A4, 100%    /    Dimensions in mm    /    Use the scale bar before checking centres.",
  );
  for (const [p, cy, flip] of [
    [arm, 86, 1],
    [tool, 202, -1],
  ]) {
    const cx = 105,
      R = p.od / 2;
    const [d, count] = p.pattern;
    const radial = p.mode === "radial" || p.mode === "cross";
    text(12, cy - 55, p.id + "    /    " + names[p.side], 4.1, 700);
    text(12, cy - 25, p.side === "arm" ? "ARM PLATE" : "TOOL PLATE", 3.3, 700);
    text(12, cy - 17, count ? count + " × M" + p.m + (radial ? " radial" : "") : "No retention");
    text(12, cy - 10, "Bore Ø" + p.bore);
    text(12, cy - 3, "Outside Ø" + p.od);
    text(12, cy + 7, flip === 1 ? "View from +Z" : "View from −Z");
    text(12, cy + 14, flip === 1 ? "+X right" : "+X left");
    text(12, cy + 21, "+Y up");
    if (p.post) {
      text(12, cy + 30, "Guide Ø" + p.post.od, 3.3, 700);
      text(12, cy + 37, p.post.depth + " projection");
      for (const [start, span] of p.post.arcs) {
        let last;
        for (let i = 0; i <= 72; i++) {
          const angle = ((start + (span * i) / 72) * Math.PI) / 180;
          const pt = [
            cx + ((flip * p.post.od) / 2) * Math.cos(angle),
            cy - (p.post.od / 2) * Math.sin(angle),
          ];
          if (last) line(...last, ...pt, 0.36, teal);
          last = pt;
        }
      }
    }
    if (p.pads) {
      text(12, cy + 30, p.cage.inner_angles.length + " inner arcs", 3.3, 700);
      text(12, cy + 37, "at 0.5 depth");
      for (const loop of p.pads) {
        const pts = loop.map(([x, y]) => [n(cx + flip * x), n(cy - y)].join(",")).join(" ");
        out.push('<polygon points="' + pts + '" fill="none" stroke="#087569" stroke-width=".17"/>');
      }
    }
    if (p.sections) {
      text(12, cy + 30, p.liners.angle === 0 ? "Round end +X" : "Round end +Y", 3.3, 700);
      text(12, cy + 37, p.liners.reach + " rail depth");
      for (const loop of [...p.sections.pads, p.sections.window]) {
        const pts = loop.map(([x, y]) => [n(cx + flip * x), n(cy - y)].join(",")).join(" ");
        out.push('<polygon points="' + pts + '" fill="none" stroke="#087569" stroke-width=".17"/>');
      }
    }
    if (p.scope || p.mode === "gauge") text(12, cy + 31, "GAUGE ONLY", 3.3, 700);
    text(161, cy - 23, "Clock " + p.clock + "°", 3.3, 700);
    text(161, cy - 16, "from S68, +Z");
    if (d)
      text(
        161,
        cy - 7,
        p.id === "A08" ? "Ø50 + Ø63" : (radial ? "Seat Ø" : count ? "PCD Ø" : "Gauge Ø") + d,
      );
    if (radial)
      text(
        161,
        cy,
        p.drive
          ? n(Math.abs(p.drive.z - (p.spigot?.[1] || p.sleeve || 0))) + " from seat"
          : "4.1 below lip",
      );
    text(161, cy + 10, "Side screws", 3.3, 700);
    text(161, cy + 17, "4 × M3 at " + db.slope + "°");
    text(161, cy + 24, "Orange ticks");
    if (p.pins?.length) text(161, cy + 33, "Pins in green");
    line(cx - R - 2, cy, cx + R + 2, cy, 0.1);
    line(cx, cy - R - 2, cx, cy + R + 2, 0.1);
    circle(cx, cy, R);
    circle(cx, cy, p.bore / 2);
    if (d) circle(cx, cy, d / 2, "#7b959c", dash);
    if (p.id === "A08") circle(cx, cy, 31.5, "#7b959c", dash);
    for (const [x, y] of p.points) {
      if (radial) {
        const sc = Math.min(R - 2, Math.hypot(x, y) + 5) / Math.hypot(x, y);
        line(cx + flip * x * 0.88, cy - y * 0.88, cx + flip * x * sc, cy - y * sc, 0.5, "#143b4d");
      } else mark(cx + flip * x, cy - y, (p.m + 0.5) / 2, "#173949");
    }
    for (const [x, y, pin] of p.pins || []) mark(cx + flip * x, cy - y, (pin + 0.5) / 2, teal);
    if (p.stop) {
      const [r, theta, diam] = p.stop,
        a = ((theta + p.clock) * Math.PI) / 180;
      circle(cx + flip * r * Math.cos(a), cy - r * Math.sin(a), diam / 2, teal, dash);
    }
    for (const ang of db.axes) {
      const a = (ang * Math.PI) / 180,
        x = flip * Math.cos(a),
        y = -Math.sin(a);
      line(cx + (R - 3) * x, cy + (R - 3) * y, cx + (R + 1.6) * x, cy + (R + 1.6) * y, 0.6, amber);
    }
  }
  text(
    12,
    260,
    "Compare centres only. Short spokes show radial axes. Orange marks locate the joint screws at the rim.",
  );
  text(
    12,
    266,
    "Check depths, pockets and interrupted supports in the STEP. Keep R66 halves together.",
  );
  text(12, 280, "100 mm", 3.8, 700);
  line(55, 279, 155, 279, 0.37, "#153545");
  for (let x = 55; x <= 155; x += 10) line(x, 276, x, 282, 0.33, "#153545");
  return out.join("") + "</g></svg>";
}
if (typeof module !== "undefined") module.exports = roundSheet;
