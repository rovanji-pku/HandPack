/* No vendor downloads or browser required. Use Node.js 20+. */
const { strict: assert } = require("node:assert");
const path = require("node:path"),
  fs = require("node:fs"),
  zlib = require("node:zlib"),
  crypto = require("node:crypto");
const root = path.resolve(__dirname, ".."),
  docs = path.join(root, "docs");
const read = (k) => fs.readFileSync(path.join(docs, k), "utf8");
const data = Object.fromEntries(
  [
    ["e66", "e66"],
    ["r66", "r66"],
    ["s68", "s68"],
    ["c05", "c05"],
    ["devices", "devices"],
    ["fit", "mating"],
  ].map(([k, n]) => [k, JSON.parse(read(n + ".json"))]),
);
const HP = require("../docs/geometry.js");
const base = "https://rovanji-pku.github.io/HandPack/";
const checked = new Set();
function asset(a, expectMotion = false) {
  const [file, hash, bytes] = a;
  const raw = fs.readFileSync(path.join(docs, "meshes", file));
  assert.equal(raw.length, bytes, file);
  assert.equal(crypto.createHash("sha256").update(raw).digest("hex").slice(0, 10), hash, file);
  const u = zlib.gunzipSync(raw);
  const chunks = HP.decode(u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength));
  assert(chunks.length);
  let moving = false;
  for (const [j, bone] of (chunks[0].rig || []).entries()) {
    assert(bone.p >= -1 && bone.p < j, file);
    assert([...bone.at, ...bone.q, ...bone.axis, ...bone.moves].every(Number.isFinite));
    assert(Math.abs(1 - Math.hypot(...bone.q)) < 1e-5);
    if (bone.moves[0] !== bone.moves[1]) moving = true;
  }
  if (expectMotion) assert(moving, file);
  for (const part of chunks) {
    if (part.bone != null) assert(part.bone >= -1 && part.bone < chunks[0].rig.length, file);
    assert.equal(part.indices.length, part.t * 3);
    assert.equal(part.position.length, part.v * 3);
    assert(
      part.indices.every((i) => i < part.v),
      file,
    );
    assert(part.position.every(Number.isFinite), file);
  }
  checked.add(file);
  return chunks;
}
function thumb(file) {
  assert(fs.existsSync(path.join(docs, "thumbs", file + ".webp")), file);
}
function compare(a, b) {
  for (const item of [
    "system",
    "side",
    "view",
    "zh",
    "hand",
    "embed",
    "pose",
    "gap",
    "signal",
    "overlays",
    "cut",
    "riser",
  ])
    assert.equal(a[item], b[item], item);
  for (const key of HP.roles) {
    assert.equal(a[key].id, b[key].id);
    assert.equal(HP.route(a, key).slug, HP.route(b, key).slug);
    assert.equal(HP.option(a, key), HP.option(b, key));
  }
}
const refs = JSON.parse(fs.readFileSync(path.join(root, "web/assets.json"), "utf8"));
assert.equal(data.devices.filter((x) => !x.sketch).length, refs.bodies.length);
for (const d of data.devices) {
  assert(
    d.ids.every((id) => data.c05.models.some((t) => t.id === id)),
    d.label,
  );
  assert(new URL(d.source).protocol === "https:");
  assert(Math.hypot(...d.up) > 0.8);
  assert(Math.hypot(...d.view) > 0.7);
  asset(d.asset, d.moving);
  thumb("device-" + d.id);
}
for (const [id, v] of Object.entries(data.fit)) {
  assert(
    data.c05.models.some((m) => m.routes.some((r) => r.refs.includes(id) && r.family === v.plate)),
    id,
  );
  asset(v.asset);
}
for (const [mode, dir] of [
  ["c05", "adapters"],
  ["e66", "axial"],
  ["r66", "direct"],
  ["s68", "manual"],
]) {
  const db = data[mode],
    n = db.models.reduce((s, m) => s + m.routes.length, 0);
  const list = fs.readFileSync(path.join(root, dir, "INDEX.md"), "utf8");
  const rows = list.split("\n").filter((l) => l.includes("|") && l.includes(base));
  assert.equal(rows.length, n, mode);
  const exact = new Set();
  for (const row of rows) {
    const locations = [...row.matchAll(/https:\/\/rovanji-pku\.github\.io\/HandPack\/\?[^)]*/g)].map(
      (u) => new URL(u[0]),
    );
    assert(locations.length > 0, row);
    for (const url of locations) {
      const x = HP.initial(data, url.search);
      assert.equal(x.system, mode);
      assert(!x.unknown.length, url.href);
      const route = HP.route(x);
      assert(row.includes(x[x.side].model), row);
      if (route.family) assert(row.includes(route.family), row);
      assert(HP.device(x) || HP.plate(x), url.href);
      if (HP.device(x) && url.searchParams.get("view") === "device") assert.equal(x.view, "device");
      if (route.family && url.searchParams.get("view") === "plate") assert.equal(x.view, "plate");
      exact.add(x[x.side].slug + "/" + route.slug);
    }
  }
  assert.equal(exact.size, n);
  for (const [id, v] of Object.entries(db.assets)) {
    const objects = asset(v);
    if (db.families[id]) {
      assert.equal(objects[0].n, id);
      thumb(mode + "-" + id);
      for (const link of Object.values(db.families[id].files))
        assert(fs.existsSync(path.join(root, link)), link);
    }
  }
  let pairs = 0;
  const choices = (side) =>
    db.models.filter((m) => m.side === side).flatMap((m) => m.routes.map((r, i) => [m, i]));
  const state = HP.initial(data, "system=" + mode);
  for (const [a, i] of choices("arm"))
    for (const [b, j] of choices("tool")) {
      const s = HP.normalize({
        ...state,
        arm: a,
        tool: b,
        pick: { arm: i, tool: j },
        pose: 63,
        gap: 78,
        overlays: true,
        cut: true,
        zh: true,
        embed: true,
      });
      const shared = HP.url(s, base);
      assert(!shared.includes("undefined"));
      compare(s, HP.initial(data, new URL(shared).search));
      if (HP.plate(s, "arm") && HP.plate(s, "tool")) {
        assert.equal(s.view, "pair");
        assert(HP.span(s, "arm") > 0 && HP.span(s, "tool") > 0);
      } else assert.notEqual(s.view, "pair");
      pairs++;
    }
  console.log(
    mode,
    db.models.length,
    "device entries,",
    n,
    "mount entries,",
    pairs,
    "round-trip pairs",
  );
}
// Validate the round joint independently of WebGL or a network.
const sheet = require("../docs/round-face.js");
const r = HP.initial(data, "?system=r66");
assert.equal(HP.span(r, "arm") + HP.span(r, "tool"), 21);
assert.equal(HP.plate(r, "arm").id, "A01");
assert.equal(HP.plate(r, "tool").id, "T02");
for (const system of ["s68", "r66", "e66"]) {
  let linked = 0;
  for (const m of data[system].models)
    for (const route of m.routes) {
      const key = m.side === "arm" ? "arm" : "hand";
      const state = HP.initial(
        data,
        "system=" +
          system +
          "&" +
          key +
          "=" +
          m.slug +
          "&" +
          key +
          "Mount=" +
          route.slug +
          "&view=plate&mate=1",
      );
      const fit = HP.contact(state, m.side);
      if (!fit) continue;
      linked++;
      if (fit.surface) {
        assert(system === "e66" && route.family === "T02");
        assert.equal(fit.key, "dex3-palm");
        const parts = asset(fit.asset);
        assert.equal(parts.filter((p) => p.n === fit.link && p.bone === -1).length, 1);
        continue;
      }
      const meta = route.mating || HP.plate(state).mating;
      assert(fit.key === meta.key || fit.key === meta.left);
      assert.equal(fit.roll, (HP.plate(state).clock || 0) + (meta.roll || 0));
      assert(
        Math.abs(Math.abs(HP.referencePose(state, m.side).dz) - HP.span(state, m.side) - 0.005) <
          1e-6,
      );
      const ref = data.c05.models.find((c) => c.slug === m.equivalent);
      assert(
        ref?.routes.some((r) => r.refs.includes(fit.key)),
        m.slug,
      );
    }
  assert.equal(linked, system === "e66" ? 24 : 23);
  for (const [slug, side, id] of [
    ["wuji-hand-2-1", "l", "wuji_379"],
    ["wuji-hand-2-2", "r", "wuji_572"],
    ["wuji-hand-2-3-l", "l", "wuji_632"],
    ["wuji-hand-2-3-r", "r", "wuji_636"],
  ]) {
    const state = HP.initial(
      data,
      "system=" + system + "&hand=" + slug + "&handMount=direct&lr=" + side,
    );
    assert.equal(HP.contact(state, "tool").key, id);
  }
}
const e = HP.initial(data, "?system=e66");
assert.equal(HP.span(e, "arm") + HP.span(e, "tool"), 21);
assert.deepEqual(e.db.axes, [345, 75, 165, 255]);
assert.equal(e.db.boltR, 32.5);
assert.equal(e.db.models.length, 74);
assert.equal(asset(e.db.assets.driver)[0].n, "Hex_key");
assert.equal(require("./driver.cjs").length, 404);
const h2 = e.db.families.T24;
assert.equal(h2.pattern[2], 60);
assert(h2.note.includes("60°") && h2.zhManual.note.includes("60°"));
for (const f of Object.values(e.db.families)) {
  const native = data.s68.families[f.id];
  const t = (f.clock * Math.PI) / 180;
  assert.equal(f.summary, f.layout);
  assert.equal(f.points.length, native.points.length);
  if (f.liners) assert.equal(f.liners.angle, (native.liners.angle + f.clock) % 360);
  if (f.cage) {
    assert.deepEqual(
      f.cage.inner_angles,
      native.cage.inner_angles.map((a) => (a + f.clock) % 360),
    );
    assert.deepEqual(
      f.cage.outer,
      native.cage.outer.map(([a, ...dims]) => [(a + f.clock) % 360, ...dims]),
    );
  }
  if (f.register?.arcs)
    assert.deepEqual(
      f.register.arcs,
      native.register.arcs.map(([a, d]) => [(a + f.clock + 360) % 360, d]),
    );
  if (["A01", "A09", "T01", "T07"].includes(f.id))
    assert.deepEqual(f.register.axialWindows.angles, e.db.axes);
  for (const [i, [x, y]] of native.points.entries()) {
    const [u, v] = f.points[i];
    assert(
      Math.hypot(x * Math.cos(t) - y * Math.sin(t) - u, x * Math.sin(t) + y * Math.cos(t) - v) < 1e-5,
      f.id,
    );
  }
}
const bolts = asset(e.db.assets.bolts);
assert.equal(bolts.length, 8);
for (const m of e.db.models) {
  for (const [i, route] of m.routes.entries()) {
    const s = { ...e, [m.side]: m, side: m.side, pick: { ...e.pick, [m.side]: i } };
    const f = HP.plate(s);
    assert.equal(HP.equivalent(s, data.s68, m.side).id, m.id);
    assert.equal(HP.equivalent(s, data.r66, m.side).id, m.id);
    assert.equal(f.od, Math.max(f.base, 74.3));
    assert(f.files.plate.startsWith("axial/cad/E66_"));
    assert(f.files.stl.startsWith("axial/print/E66_"));
    const old = data.s68.families[f.id],
      a = (f.clock * Math.PI) / 180;
    for (const key of ["points", "pins"])
      for (const [j, [x, y]] of (old[key] || []).entries()) {
        const [u, v] = f[key][j];
        assert(
          Math.hypot(u - x * Math.cos(a) + y * Math.sin(a), v - y * Math.cos(a) - x * Math.sin(a)) <
            0.00001,
        );
      }
    const svg = sheet(HP.plate(s, "arm"), HP.plate(s, "tool"), { arm: "A&B", tool: "<hand>" }, s.db);
    assert(svg.includes("E66") && svg.includes("A&amp;B") && svg.includes("&lt;hand>"));
    assert(!/undefined|NaN|Infinity|Corner holes|Side screws|68 × 68/.test(svg));
    assert.equal(svg.split("4 × M3 on Ø65").length - 1, 2);
    if (f.rise > 0) assert(svg.includes("<polygon"));
    for (const show of [true, false])
      for (let g = 0; g <= 100; g++) {
        s.gap = g;
        s.overlays = show;
        const phase = HP.axialMotion(s);
        assert(phase.hand >= 0 && phase.lift >= 0);
        if (phase.lift > 0.001) assert(phase.travel >= s.db.prestage - 0.0001);
        if (
          show &&
          HP.contact(s, "tool") &&
          HP.plate(s, "tool").order === "plate-first" &&
          phase.travel > 0
        )
          assert.equal(phase.hand, 35);
        for (const h of bolts) {
          const pose = HP.axialPose(s, h.n);
          if (h.g === "bolt") {
            assert(Math.abs(pose.xyz[2] + phase.lift + phase.travel) < 0.00001);
            assert(Math.abs((pose.spin * s.db.pitch) / (2 * Math.PI) + phase.thread) < 0.00001);
            assert(Math.abs(Math.hypot(...pose.at) - 32.5) < 1e-5);
          } else assert(Math.abs(pose.xyz[2] - phase.lift - phase.nut) < 0.00001);
        }
      }
  }
}
for (const name of ["station", "section"]) {
  const parts = asset(e.db.assets[name]);
  assert.deepEqual(
    parts.map((t) => t.n),
    ["key", "socket", "nut", "screw"],
  );
}
for (let frame = 0; frame <= 100; frame++) {
  const [a, b, n, bolt] = ["key", "socket", "nut", "screw"].map((name) =>
    HP.stationPose(e.db, name, frame / 100),
  );
  assert(Math.abs(a.xyz[2] + b.xyz[2]) < 1e-7);
  if (frame >= 16) assert(Math.abs(n.xyz[2] - a.xyz[2]) < 1e-7);
  if (frame <= 57) assert(b.xyz[2] - bolt.xyz[2] > 12.04999);
  if (frame >= 57) assert.equal(a.xyz[2], 0);
  if (frame >= 76) assert(Math.abs(bolt.xyz[2] - (bolt.spin * e.db.pitch) / (2 * Math.PI)) < 1e-7);
}
const keyframes = require("./station.cjs");
assert.equal(keyframes.length, 101);
for (const name of ["station", "section"]) {
  const parts = asset(r.db.assets[name]);
  assert.deepEqual(
    parts.map((x) => x.n),
    ["key", "socket", "nut", "screw"],
  );
  for (const part of parts.slice(0, 2)) {
    const ys = part.position.filter((x, i) => i % 3 === 1);
    assert(Math.max(...ys) > 8);
    if (name === "section") assert(Math.min(...ys) >= -0.001);
    else assert(Math.min(...ys) < -8);
  }
}
for (const { percent, poses } of keyframes) {
  const { key, socket, nut, screw } = poses;
  assert.equal(key.xyz[2] + socket.xyz[2], 0);
  const equal = (a, b) => assert(Math.abs(a - b) < 1e-6);
  if (percent <= 16) equal(nut.xyz[0], -r.db.station.feed * nut.axis[0]);
  if (percent >= 32) equal(nut.xyz[2], key.xyz[2]);
  if (percent >= 57) equal(key.xyz[2], 0);
  if (percent <= 57) equal(screw.xyz[0], r.db.station.withdraw * screw.axis[0]);
  if (percent >= 76) equal(screw.xyz[0] / screw.axis[0], (screw.spin * r.db.pitch) / (2 * Math.PI));
  if (percent === 100) equal(screw.spin, 0);
}
const hw = asset(r.db.assets.bolts);
assert.equal(hw.length, 8);
for (const p of hw) {
  const z = HP.roundPose(r.db, p.n, 0);
  assert(Math.hypot(...z.xyz) < 1e-8 && z.spin === 0);
  for (let i = 0; i <= 100; i++) {
    const g = i / 100,
      m = HP.roundPose(r.db, p.n, g);
    const arm = HP.roundPose(r.db, "arm", g).xyz[2],
      tool = HP.roundPose(r.db, "tool", g).xyz[2];
    assert.equal(arm + tool, 0);
    if (p.g === "nut") {
      assert.equal(m.xyz[2], arm);
      continue;
    }
    assert.equal(p.g, "bolt");
    const t = Math.min(g / 0.45, 1) * r.db.withdraw;
    assert(Math.abs(Math.hypot(...m.axis) - 1) < 1e-7);
    assert(Math.abs((m.spin * r.db.pitch) / (Math.PI * 2) - Math.min(t, r.db.threadTravel)) < 1e-6);
    assert(Math.abs(m.xyz[2] - tool + t * Math.sin((r.db.slope * Math.PI) / 180)) < 1e-6);
    assert(arm === 0 || t === r.db.withdraw);
    if (i === 45) {
      // The complete shank has to clear even the widest receiver before the plates move.
      const rad =
        Math.max(
          ...Object.values(r.db.families)
            .filter((x) => x.side === "tool")
            .map((x) => x.od),
        ) / 2;
      for (let j = 0; j < p.position.length; j += 3) {
        assert(Math.hypot(m.xyz[0] + p.position[j], m.xyz[1] + p.position[j + 1]) > rad + 0.5);
      }
    }
  }
}
for (const m of r.db.models) {
  const s = { ...r, [m.side]: m };
  const old = HP.equivalent(s, data.s68, m.side);
  assert.equal(old.id, m.id);
  for (const [i, route] of m.routes.entries()) {
    s.pick[m.side] = i;
    const f = r.db.families[route.family],
      legacy = data.s68.families[route.family],
      ang = (f.clock * Math.PI) / 180;
    assert.equal(f.side, m.side);
    assert(f.files.plate.startsWith("direct/cad/R66_"));
    assert(f.files.stl.startsWith("direct/print/R66_"));
    for (const key of ["points", "pins"]) {
      for (const [j, [x, y]] of (legacy[key] || []).entries()) {
        const [a, b] = f[key][j];
        assert(
          Math.hypot(
            a - x * Math.cos(ang) + y * Math.sin(ang),
            b - x * Math.sin(ang) - y * Math.cos(ang),
          ) < 1e-4,
        );
      }
    }
    const svg = sheet(HP.plate(s, "arm"), HP.plate(s, "tool"), { arm: "A&B", tool: "<hand>" }, r.db);
    assert(svg.includes("R66") && svg.includes("A&amp;B") && svg.includes("&lt;hand>"));
    assert(!/undefined|NaN|Infinity|Corner holes|68 × 68/.test(svg));
  }
}
for (const mode of ["r66", "s68"]) {
  for (const [hand, mount, code, id, span, roll] of [
    ["sharpa-wave-w01-r-wrist-a", "direct", "T29", "wrist_A", 10, 0],
    ["sharpa-wave-w01-r", "direct", "T30", "wrist_B", 10, 0],
    ["sharpa-wave-w01-r", "keep", "T03", "flange_B", 10, mode === "r66" ? -40.4 : 0],
    ["agilex-piper-two-finger-gripper", "keep", "T01", "piper-converter", 10, 60],
    ["agilex-piper-two-finger-gripper", "direct", "T31", "gripper_base", 16.5, 0],
  ]) {
    const s = HP.initial(
      data,
      "?system=" + mode + "&hand=" + hand + "&handMount=" + mount + "&mate=1",
    );
    assert(!s.unknown.length);
    assert.equal(HP.plate(s).key, code);
    assert.equal(HP.contact(s, "tool").key, id);
    assert.equal(HP.span(s, "tool"), span);
    for (let gap = 0; gap <= 100; gap++) {
      s.gap = gap;
      const q = HP.referencePose(s, "tool");
      const offset = mode === "s68" ? (46.5 * gap) / 100 : (45 * Math.max(0, gap - 45)) / 55;
      assert(Math.abs(q.dz + span + 0.005 + offset) < 1e-6);
      assert(Math.abs(q.radians - (roll * Math.PI) / 180) < 1e-6);
    }
  }
}
for (const [mount, code, height, gain] of [
  ["nested", "T50O", 35.9, 24.4],
  ["keep", "T50", 38, 26.5],
  ["direct", "T38O", 30, 24.4],
]) {
  const v = HP.initial(data, "?hand=agibot-omnihand-o12&handMount=" + mount);
  assert.equal(HP.plate(v).key, code);
  assert.equal(HP.span(v, "tool"), height);
  assert.equal(HP.delta(v, "tool"), gain);
}
assert(HP.initial(data, "?system=unknown").unknown.length);
assert(HP.initial(data, "?arm=not-a-model").unknown.length);
assert(HP.initial(data, "?hand=unitree-dex3-1-standalone-right&view=device&pose=500").pose === 100);
const left = HP.initial(data, "?hand=wuji-wuji-hand-2-3&handMount=direct&lr=l");
assert.equal(HP.contact(left, "tool").key, "wuji_632");
assert.equal(HP.equivalent(left, data.s68, "tool").slug, "wuji-hand-2-3-l");
assert.equal(HP.delta(left, "tool"), 7);
assert(HP.search(left.tool, "舞肌 2.3"));
assert.equal(HP.option(HP.initial(data, "?arm=rokae-xmate-cr12-12-1-4c"), "arm"), "R50");
const all = fs.readdirSync(path.join(docs, "meshes")).filter((x) => x.endsWith(".hpm"));
assert(
  all.every((k) => checked.has(k)),
  "unused mesh",
);
for (const name of ["index.html", "film.html", "library.html", "models.html", "joint.html"]) {
  for (const m of read(name).matchAll(/(?:src|href)="([^"]+)"/g)) {
    if (/^(https?:|#)/.test(m[1])) continue;
    assert(fs.existsSync(path.join(docs, m[1].split("?")[0])), name + " " + m[1]);
  }
}
for (const url of fs
  .readFileSync(path.join(root, "GALLERY.md"), "utf8")
  .matchAll(/(?:src|href)="([^"]+)"/g)) {
  const s = url[1].replaceAll("&amp;", "&");
  if (!s.startsWith("http")) assert(fs.existsSync(path.join(root, s)), s);
  else if (s.startsWith(base + "?"))
    assert.deepEqual(HP.initial(data, new URL(s).search).unknown, [], s);
}
console.log(
  checked.size,
  "mesh packs checked,",
  data.devices.length,
  "device views,",
  Object.keys(data.fit).length,
  "registered visuals",
);
