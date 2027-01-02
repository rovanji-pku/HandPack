/* HandPack · Shared URL, projection and catalogue rules. */
"use strict";
const HP = (() => {
  const systems = ["c05", "e66", "r66", "s68"];
  const roles = ["arm", "tool"];
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const percent = (s, missing = 0) =>
    s == null || s === "" || !Number.isFinite(+s) ? missing : clamp(Math.round(+s), 0, 100);
  const route = (s, k = s.side) => s[k]?.routes[s.pick[k]];
  const plate = (s, k = s.side) => s.db.families[route(s, k)?.family];
  const option = (s, k) =>
    s.system === "c05"
      ? k === "arm" && s.riser && plate(s, k)?.key === "A50"
        ? "R50"
        : route(s, k)?.option || ""
      : "";
  function deviceList(s, k = s.side) {
    const m = s[k],
      slug = s.system !== "c05" ? m.equivalent : m.slug;
    const source = s.devices.filter((d) => d.ids.includes(k + "-" + slug));
    if (s.system !== "c05" && m.slug.startsWith("wuji-hand-2-3-"))
      return source.filter((d) => m.slug.endsWith("-" + d.hand?.toLowerCase()));
    return source;
  }
  const device = (s, k = s.side) =>
    deviceList(s, k).find((d) => d.hand === s.hand) || deviceList(s, k)[0];
  function contact(s, k) {
    if (s.system !== "c05") {
      const f = plate(s, k),
        r = route(s, k)?.mating || f?.mating;
      if (s.system === "e66" && f?.id === "T02") {
        // Reuse the licensed visual palm for access only. Its exterior
        // omits the mounting bores, which are checked against the STEP.
        const palm = s.devices.find((d) => d.id === "unitree-277");
        return palm
          ? {
              key: "dex3-palm",
              asset: palm.asset,
              link: "right_hand_palm_link",
              surface: true,
              roll: f.clock,
            }
          : null;
      }
      if (!r) return null;
      const key = s.hand === "L" && r.left ? r.left : r.key;
      if (!s.fit[key]) return null;
      return { ...s.fit[key], key, roll: r.roll + (f.clock || 0) };
    }
    const refs = route(s, k)?.refs?.filter((key) => s.fit[key]) || [];
    if (!refs.length) return null;
    const l = ["wuji_235", "wuji_379", "wuji_571", "wuji_632"];
    const ref = refs.find((key) => (s.hand === "L" ? l.includes(key) : !l.includes(key))) || refs[0];
    return { ...s.fit[ref], key: ref };
  }
  function span(s, k) {
    const f = plate(s, k);
    if (!f) return null;
    if (s.system !== "c05") {
      if (f.drive?.z != null && f.mount === "Factory adapter") return f.height + (f.spigot?.[1] || 0);
      return f.height + (f.spigot?.[1] || 0) + (f.sleeve || 0);
    }
    return (
      Math.abs(f.check.assembly_face_z_mm) +
      (option(s, k) === "S63" ? 7 : option(s, k) === "R50" ? 52 : 0)
    );
  }
  function referencePose(s, k) {
    const sign = k === "arm" ? 1 : -1;
    const f = s.gap / 100,
      stack = s.view === "pair";
    if (s.system === "e66") {
      const motion = axialMotion(s);
      const lift = stack ? motion.lift + (k === "arm" ? motion.wrist : motion.hand) : f * 25;
      return {
        dz: sign * (span(s, k) + 0.005 + lift),
        radians: ((contact(s, k)?.roll || 0) * Math.PI) / 180,
      };
    }
    if (s.system !== "c05") {
      const m = contact(s, k);
      const lift = !stack
        ? 25 * f
        : s.system === "r66"
          ? 45 * clamp((f - 0.45) / 0.55, 0, 1)
          : 46.5 * f;
      return { dz: sign * (span(s, k) + 0.005 + lift), radians: ((m?.roll || 0) * Math.PI) / 180 };
    }
    const op = option(s, k);
    const raise = stack ? (op === "R50" ? 52 : op === "S63" ? -7 : 0) : 0;
    const lift = f * (!stack ? 25 : sign > 0 ? (raise ? 62 : 46) : raise ? 94 : 74);
    return {
      dz: plate(s, k).check.assembly_face_z_mm + raise + sign * (0.005 + lift),
      radians: sign > 0 && raise ? Math.PI / 8 : 0,
    };
  }
  function delta(s, k) {
    if (s.system !== "c05") return null;
    const list = s[k].routes,
      d = list.find((v) => v.mode === "direct"),
      o =
        route(s, k).mode === "keep" && route(s, k).oem_mm != null
          ? route(s, k)
          : list.find((v) => v.mode === "keep" && v.oem_mm != null);
    if (!d || !o || route(s, k).slug === "breakaway" || o.level === "GAUGE") return null;
    const z = (v) =>
      Math.abs(s.db.families[v.family].check.assembly_face_z_mm) +
      (v.oem_mm || 0) +
      (v.option === "S63" ? 7 : 0);
    return Math.round(1000 * (z(o) - z(d))) / 1000;
  }
  function normalize(s) {
    if (plate(s, "arm")?.key !== "A50") s.riser = false;
    if (!plate(s, s.side)) {
      s.view = device(s) ? "device" : "plate";
    } else if (s.view === "device" && !device(s)) s.view = "plate";
    else if (s.view === "pair" && roles.some((k) => !plate(s, k))) s.view = "plate";
    if (!deviceList(s, "tool").some((d) => d.hand === s.hand))
      s.hand = deviceList(s, "tool")[0]?.hand || "R";
    return s;
  }
  function initial(data, query) {
    const u = new URLSearchParams(query);
    const system = systems.includes(u.get("system")) ? u.get("system") : "c05",
      db = data[system];
    const side = roles.includes(u.get("side"))
      ? u.get("side")
      : u.has("arm") && !u.has("hand")
        ? "arm"
        : "tool";
    const s = {
      system,
      side,
      db,
      devices: data.devices,
      fit: data.fit,
      pick: {},
      unknown: [],
      zh: u.get("lang") === "zh",
      embed: u.get("embed") === "1",
      hand: u.get("lr") === "l" ? "L" : "R",
      view: ["pair", "plate", "device"].includes(u.get("view")) ? u.get("view") : "pair",
      gap: percent(u.get("gap")),
      pose: percent(u.get("pose"), 16),
      riser: u.get("riser") === "1",
      overlays: u.get("mate") === "1",
      signal: u.get("signal") !== "0",
      cut: u.get("cut") === "1",
    };
    if (u.has("system") && system !== u.get("system")) s.unknown.push(u.get("system"));
    for (const k of roles) {
      const key = k === "arm" ? "arm" : "hand";
      const wanted = u.get(key);
      const list = db.models.filter((m) => m.side === k);
      let m = list.find((m) => m.slug === wanted || m.id === wanted);
      if (!m && wanted) s.unknown.push(wanted);
      m =
        m ||
        list.find(
          (m) =>
            m.slug ===
            (k === "arm"
              ? "realman-rm75-b"
              : system !== "c05"
                ? "unitree-dex3-1-r"
                : "unitree-dex3-1-standalone-right"),
        ) ||
        list[0];
      const mode = u.get(key + "Mount");
      const idx = m.routes.findIndex((r) => r.slug === mode);
      if (mode && idx < 0) s.unknown.push(mode);
      s[k] = m;
      s.pick[k] = Math.max(idx, 0);
    }
    return normalize(s);
  }
  function url(s, base, embed = s.embed) {
    const u = new URL(base);
    u.search = "";
    u.hash = "";
    const p = u.searchParams;
    if (s.system !== "c05") p.set("system", s.system);
    for (const k of roles) {
      const name = k === "arm" ? "arm" : "hand";
      p.set(name, s[k].slug);
      if (s[k].routes.length > 1) p.set(name + "Mount", route(s, k).slug);
    }
    p.set("side", s.side);
    p.set("view", s.view);
    if (s.zh) p.set("lang", "zh");
    if (s.gap) p.set("gap", s.gap);
    if (s.pose !== 16) p.set("pose", s.pose);
    if (s.riser) p.set("riser", "1");
    if (s.overlays) p.set("mate", "1");
    if (!s.signal) p.set("signal", "0");
    if (s.hand === "L") p.set("lr", "l");
    if (s.cut) p.set("cut", "1");
    if (embed) p.set("embed", "1");
    return u.href;
  }
  // Threaded withdrawal first. The square nuts stay with the keyed arm plate.
  // Axis points out of the tool plate, downwards from the radial plane.
  function roundPose(db, name, amount) {
    const phase = clamp(amount / 0.45, 0, 1);
    const lift = 20 * clamp((amount - 0.45) / 0.55, 0, 1);
    if (name === "arm" || name.startsWith("Square_")) return { xyz: [0, 0, lift], spin: 0 };
    if (name === "tool") return { xyz: [0, 0, -lift], spin: 0 };
    const idx = db.axes[Number(name.match(/^M3x8_(\d+)$/)?.[1]) - 1];
    if (!Number.isFinite(idx)) throw Error("Unknown R66 hardware " + name);
    const a = (idx * Math.PI) / 180,
      slope = (db.slope * Math.PI) / 180;
    const axis = [Math.cos(a) * Math.cos(slope), Math.sin(a) * Math.cos(slope), -Math.sin(slope)];
    const travel = db.withdraw * phase;
    const xyz = axis.map((n, i) => n * travel - (i === 2 ? lift : 0));
    const at = [db.nutR * Math.cos(a), db.nutR * Math.sin(a), db.axisZ];
    const spin = (2 * Math.PI * Math.min(db.threadTravel, travel)) / db.pitch;
    return { xyz, axis, at, spin };
  }
  // Reverse the actual assembly order. A retained flange may cover the
  // heads. Under the Dex3 palm the screws stay in the plate during release.
  function axialMotion(s) {
    const gap = s.gap / 100,
      db = s.db,
      face = plate(s, "tool");
    const mounted = s.overlays && Boolean(contact(s, "tool"));
    const blocked = mounted && (face.order === "plate-first" || face.order === "gauge");
    const staged = mounted && face.order === "short-key";
    const t = blocked ? clamp((gap - 0.24) / 0.76, 0, 1) : gap;
    const stage = (a, b) => clamp((t - a) / (b - a), 0, 1);
    const thread = stage(0, 0.24) * db.threadTravel;
    const withdraw = staged ? db.prestage : db.withdraw;
    const travel =
      thread +
      stage(0.24, 0.55) * (withdraw - db.threadTravel) +
      stage(0.78, 1) * (db.withdraw - withdraw);
    const lift = stage(0.55, 1) * 18;
    return {
      thread,
      travel,
      lift,
      nut: 10 * stage(0.78, 1),
      wrist: 25 * stage(0.59, 0.92),
      hand: blocked ? 35 * clamp(gap / 0.24, 0, 1) : 31 * stage(0.59, 0.92),
    };
  }
  // The last quarter-turn, with the short key lifted fully out of the
  // socket before a 60° return stroke. The other three screws remain fixed.
  function keyMotion(db, t, index) {
    const ease = (a, b) => {
      const u = clamp((t - a) / (b - a), 0, 1);
      return u * u * (3 - 2 * u);
    };
    const driven = 60 * ease(0.16, 0.32) + 30 * ease(0.76, 1);
    const reset = 60 * ease(0.57, 0.67);
    const rise = db.driver.retract * (1 - ease(0, 0.16) + ease(0.32, 0.57) - ease(0.67, 0.76));
    const rad = Math.PI / 180,
      angle = db.axes[index - 1] * rad;
    const at = [db.boltR * Math.cos(angle), db.boltR * Math.sin(angle), 0];
    const travel = ((90 - driven) * db.pitch) / 360;
    const axis = [0, 0, 1];
    return {
      screw: { xyz: [0, 0, -travel], spin: (driven - 90) * rad, axis, at },
      driver: {
        xyz: [at[0], at[1], db.driver.headTop + db.driver.engagement - travel - rise],
        spin: angle + (-30 + driven - reset) * rad,
        axis,
        at: [0, 0, 0],
      },
      travel,
      rise,
      reset,
    };
  }
  function axialPose(s, role) {
    if (s.driver && (role === "driver" || role === "M3x16_" + s.driver)) {
      const p = keyMotion(s.db, s.amount, s.driver);
      return role === "driver" ? p.driver : p.screw;
    }
    const { lift, travel, thread, nut } = axialMotion(s);
    if (role === "arm" || role.startsWith("Hex_"))
      return { xyz: [0, 0, lift + (role === "arm" ? 0 : nut)], spin: 0 };
    if (role === "tool") return { xyz: [0, 0, -lift], spin: 0 };
    const angle = (s.db.axes[Number(role.match(/^M3x16_(\d+)$/)?.[1]) - 1] * Math.PI) / 180;
    if (!Number.isFinite(angle)) throw Error("Unknown axial component");
    return {
      xyz: [0, 0, -lift - travel],
      axis: [0, 0, 1],
      at: [s.db.boltR * Math.cos(angle), s.db.boltR * Math.sin(angle), 0],
      spin: (-2 * Math.PI * thread) / s.db.pitch,
    };
  }
  function stationPose(db, role, t) {
    const q = db.station;
    const blend = (a, b) => {
      const x = clamp((t - a) / (b - a), 0, 1);
      return x * x * (3 - 2 * x);
    };
    if (db.system === "e66") {
      const split = (q.spread * (1 - blend(0.32, 0.57))) / 2;
      const motion = (z, spin = 0) => ({ xyz: [0, 0, z], spin, at: [0, 0, 0], axis: [0, 0, 1] });
      if (role === "key") return motion(split);
      if (role === "socket") return motion(-split);
      if (role === "nut") return motion(split + q.lift * (1 - blend(0, 0.16)));
      if (role !== "screw") throw Error("Unknown E66 component");
      const thread = db.threadTravel * (1 - blend(0.76, 1));
      const travel =
        thread +
        (q.withdraw - q.stage) * (1 - blend(0.16, 0.32)) +
        (q.stage - db.threadTravel) * (1 - blend(0.57, 0.76));
      return motion(-split - travel, (-thread * 2 * Math.PI) / db.pitch);
    }
    const slope = (db.slope * Math.PI) / 180;
    const axis = [Math.cos(slope), 0, -Math.sin(slope)];
    const spread = (q.spread * (1 - blend(0.32, 0.57))) / 2;
    const at = [0, 0, db.axisZ];
    const move = (dist, height, spin = 0) => ({
      xyz: [axis[0] * dist, 0, height + axis[2] * dist],
      spin,
      at,
      axis,
    });
    if (role === "key") return move(0, spread);
    if (role === "socket") return move(0, -spread);
    if (role === "nut")
      return move(-q.feed * (1 - blend(0.16, 0.32)), spread - q.lift * (1 - blend(0, 0.16)));
    if (role !== "screw") throw Error("Unknown sample component");
    const threaded = db.threadTravel * (1 - blend(0.76, 1));
    const travel = threaded + (q.withdraw - db.threadTravel) * (1 - blend(0.57, 0.76));
    return move(travel, -spread, (threaded * 2 * Math.PI) / db.pitch);
  }
  function equivalent(s, next, k) {
    if (s.system !== "c05" && ("axes" in next || "ears" in next))
      return next.models.find((m) => m.side === k && m.slug === s[k].slug) || null;
    const v = s[k],
      id = s.system === "c05" ? v.slug : v.equivalent;
    const matches = next.models.filter(
      (m) => m.side === k && (s.system === "c05" ? m.equivalent : m.slug) === id && !!id,
    );
    if (matches.length === 1) return matches[0];
    if (matches.length === 2 && v.brand === "WUJI")
      return matches.find((m) => m.slug.endsWith("-" + s.hand.toLowerCase()));
    return null;
  }
  function search(m, q) {
    const key = (t) =>
      String(t || "")
        .normalize("NFKC")
        .toLowerCase()
        .replace(/[^a-z0-9\u3400-\u9fff]/g, "");
    const haystack = key(
      [
        m.brand + m.model,
        m.zh + m.model,
        m.slug,
        ...m.routes.flatMap((x) => [x.family, x.ring, x.label]),
      ].join(" "),
    );
    return q
      .trim()
      .split(/\s+/)
      .every((v) => haystack.includes(key(v)));
  }
  function decode(raw) {
    const bl = new DataView(raw);
    if (bl.getUint32(0, false) !== 0x48503031) throw Error("Unexpected mesh format");
    const n = bl.getUint32(4, true),
      start = n + 8;
    const h = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 8, n)));
    for (const p of h.parts) {
      const v = new Int16Array(raw, start + p.offset, 3 * p.v);
      p.position = Float32Array.from(v, (a) => a / h.scale);
      p.indices = new (p.width === 4 ? Uint32Array : Uint16Array)(raw, start + p.faces, 3 * p.t);
    }
    return h.parts;
  }
  return {
    roles,
    systems,
    roundPose,
    axialPose,
    keyMotion,
    axialMotion,
    stationPose,
    clamp,
    route,
    plate,
    option,
    deviceList,
    device,
    contact,
    referencePose,
    span,
    delta,
    normalize,
    initial,
    url,
    equivalent,
    search,
    decode,
  };
})();
if (typeof module !== "undefined") module.exports = HP;
