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
  ["s68", "manual"],
]) {
  const db = data[mode],
    n = db.models.reduce((s, m) => s + m.routes.length, 0);
  const list = fs.readFileSync(path.join(root, dir, "INDEX.md"), "utf8");
  const rows = list.split("\n").filter((l) => l.includes(base));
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
for (const name of ["index.html", "film.html", "library.html", "models.html"]) {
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
