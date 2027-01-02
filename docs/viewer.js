/* One renderer for the full explorer and its embedded card. Axis units are mm. */
"use strict";
function makeViewport(host, notify, inspect) {
  const T = THREE;
  const renderer = new T.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: "low-power",
  });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.outputEncoding = T.sRGBEncoding;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.localClippingEnabled = true;
  const canvas = renderer.domElement;
  canvas.tabIndex = 0;
  canvas.setAttribute(
    "aria-label",
    "3D model. Drag to rotate or use arrow keys. Use plus or minus to zoom.",
  );
  host.append(canvas);
  const scene = new T.Scene(),
    root = new T.Group();
  scene.add(root);
  const camera = new T.OrthographicCamera(-80, 80, 80, -80, 0.1, 12000);
  camera.up.set(0, 0, 1);
  camera.position.set(400, -650, -320);
  const orbit = new T.OrbitControls(camera, canvas);
  orbit.enablePan = false;
  orbit.minZoom = 0.48;
  orbit.maxZoom = 7;
  orbit.rotateSpeed = 0.75;
  orbit.zoomSpeed = 0.76;
  const plane = new T.Plane(new T.Vector3(1, 0, 0), 0);
  const lights = new T.Group();
  scene.add(lights);
  lights.add(new T.HemisphereLight(0xffffff, 0xb7c7d1, 0.58));
  for (const [x, y, z, c, p] of [
    [-0.55, 0.93, 0.92, 0xfff7e7, 0.99],
    [0.9, 0.36, -0.68, 0xbbe9ff, 0.91],
    [0.7, -0.24, 0.61, 0xffffff, 0.47],
    [-0.9, -0.7, -0.12, 0x88bacc, 0.37],
  ]) {
    const lamp = new T.DirectionalLight(c, p);
    lamp.position.set(x, y, z);
    lights.add(lamp);
  }
  const cn = document.createElement("canvas");
  cn.width = 512;
  cn.height = 256;
  const ctx = cn.getContext("2d");
  ctx.fillStyle = "#2b3843";
  ctx.fillRect(0, 0, 512, 256);
  for (const [x, y, w, h, c] of [
    [0, 0, 512, 40, "#bfced9"],
    [165, 18, 120, 99, "#fff"],
    [340, 32, 30, 204, "#eaf9ff"],
    [5, 88, 80, 92, "#fae6c7"],
    [100, 200, 265, 45, "#cedce7"],
  ]) {
    ctx.fillStyle = c;
    ctx.fillRect(x, y, w, h);
  }
  const tx = new T.CanvasTexture(cn);
  tx.encoding = T.sRGBEncoding;
  tx.mapping = T.EquirectangularReflectionMapping;
  const pmrem = new T.PMREMGenerator(renderer);
  scene.environment = pmrem.fromEquirectangular(tx).texture;
  pmrem.dispose();
  tx.dispose();
  const cache = new Map();
  const matCache = new Map();
  const palette = {
    arm: "386585",
    tool: "16877e",
    sea: "087c77",
    dark: "213749",
    ivory: "e9dbc2",
    deep: "2b4959",
    ceramic: "c4d0d7",
    graph: "2b4051",
    gold: "e8aa4e",
    amber: "e88c31",
    handle: "00aaa0",
    mating: "ba8859",
  };
  let version = 0,
    current = null,
    live = [],
    joints = [],
    items = [],
    sensorKeys = [],
    up = new T.Vector3(0, 0, 1),
    direction = new T.Vector3(1, -1.68, -1.13);
  let span = 80,
    mode = "iso",
    ready = false;
  const render = () => {
    lights.quaternion.copy(camera.quaternion);
    renderer.render(scene, camera);
  };
  orbit.addEventListener("change", render);
  function resize() {
    const w = Math.max(1, host.clientWidth),
      h = Math.max(1, host.clientHeight),
      ar = w / h;
    renderer.setSize(w, h, false);
    camera.left = -span * Math.max(1, ar);
    camera.right = -camera.left;
    camera.top = span / Math.min(1, ar);
    camera.bottom = -camera.top;
    camera.updateProjectionMatrix();
    render();
  }
  new ResizeObserver(resize).observe(host);
  function shade(p, s) {
    const sig = p.g === "signal";
    const hex = sig
      ? p.c === "feed" || p.c === "power"
        ? "ee783a"
        : "04acba"
      : p.g === "collar"
        ? "cf8029"
        : palette[p.c] || s.db.colors?.[p.c] || "74838b";
    const id = hex + (p.g === "body" ? "-body" : "") + (sig ? "-sig" : "");
    if (!matCache.has(id)) {
      const isDevice = p.g === "body";
      matCache.set(
        id,
        new T.MeshStandardMaterial({
          color: new T.Color("#" + hex).convertSRGBToLinear(),
          metalness: isDevice ? 0.29 : sig ? 0.12 : 0.52,
          roughness: p.g === "mating" ? 0.43 : isDevice ? 0.4 : 0.325,
          envMapIntensity: 0.69,
          side: T.DoubleSide,
        }),
      );
    }
    return matCache.get(id);
  }
  // Retain machined corners on the indexed wrist meshes. Weight adjacent
  // normals by angle at the vertex so thin triangles do not leave fan marks.
  function wristGeometry(indexed) {
    const g = indexed.toNonIndexed(),
      idx = indexed.index.array,
      p = g.getAttribute("position");
    const corners = Array.from({ length: indexed.getAttribute("position").count }, () => []);
    const normals = new Float32Array(3 * p.count);
    const v = [new T.Vector3(), new T.Vector3(), new T.Vector3()];
    const u = new T.Vector3(),
      w = new T.Vector3(),
      n = new T.Vector3(),
      sum = new T.Vector3();
    for (let i = 0; i < p.count; i += 3) {
      for (let j = 0; j < 3; j++) v[j].fromBufferAttribute(p, i + j);
      n.crossVectors(u.subVectors(v[1], v[0]), w.subVectors(v[2], v[0])).normalize();
      for (let j = 0; j < 3; j++) {
        u.subVectors(v[(j + 1) % 3], v[j]);
        w.subVectors(v[(j + 2) % 3], v[j]);
        corners[idx[i + j]].push({ index: i + j, normal: n.clone(), angle: u.angleTo(w) });
      }
    }
    for (const row of corners)
      for (const c of row) {
        sum.set(0, 0, 0);
        for (const q of row)
          if (c.normal.dot(q.normal) > 0.68) sum.addScaledVector(q.normal, q.angle);
        sum.normalize().toArray(normals, 3 * c.index);
      }
    g.setAttribute("normal", new T.BufferAttribute(normals, 3));
    indexed.dispose();
    return g;
  }
  function fetchAsset(entry) {
    const url = "meshes/" + entry[0] + "?v=" + entry[1];
    if (cache.has(url)) {
      const q = cache.get(url);
      cache.delete(url);
      cache.set(url, q);
      return q;
    }
    const q = (async () => {
      let data;
      if (globalThis.HPBundle) data = globalThis.HPBundle.mesh(entry[0]);
      else {
        const r = await fetch(url);
        if (!r.ok) throw Error("Mesh request " + r.status + " " + url);
        data = await r.arrayBuffer();
      }
      if (new Uint8Array(data)[0] === 31) {
        data = await new Response(
          new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip")),
        ).arrayBuffer();
      }
      const parts = HP.decode(data);
      const meshes = parts.map((p) => {
        let g = new T.BufferGeometry();
        g.setAttribute("position", new T.BufferAttribute(p.position, 3));
        g.setIndex(new T.BufferAttribute(p.indices, 1));
        if (p.g === "mating") g = wristGeometry(g);
        else g.computeVertexNormals();
        g.computeBoundingBox();
        return { n: p.n, g: p.g, c: p.c, bone: p.bone ?? -1, geometry: g };
      });
      return { meshes, rig: parts[0].rig || [] };
    })();
    cache.set(url, q);
    q.catch(() => cache.delete(url));
    return q;
  }
  function cleanCache() {
    while (cache.size > 17) {
      const oldest = cache.keys().next().value,
        p = cache.get(oldest);
      cache.delete(oldest);
      p.then((a) =>
        a.meshes.forEach((m) => {
          m.geometry.dispose();
          m.edge?.geometry.dispose();
        }),
      ).catch(() => {});
    }
  }
  function configureRig(nodes) {
    return nodes.map((j) => ({
      ...j,
      position: new T.Vector3().fromArray(j.at),
      orientation: new T.Quaternion().fromArray(j.q),
      unit: new T.Vector3().fromArray(j.axis).normalize(),
      matrix: new T.Matrix4(),
    }));
  }
  const unit = new T.Vector3(1, 1, 1),
    rot = new T.Quaternion(),
    shift = new T.Vector3();
  function pose(amount) {
    for (const j of joints) {
      const a = j.moves[0] + amount * (j.moves[1] - j.moves[0]);
      rot.copy(j.orientation);
      shift.copy(j.position);
      if (j.kind === "prismatic") shift.add(j.unit.clone().multiplyScalar(a).applyQuaternion(rot));
      else rot.multiply(new T.Quaternion().setFromAxisAngle(j.unit, a));
      j.matrix.compose(shift, rot, unit);
      if (j.p >= 0) j.matrix.premultiply(joints[j.p].matrix);
    }
    for (const { obj, bone } of items)
      if (bone >= 0) {
        obj.matrix.copy(joints[bone].matrix);
        obj.matrixWorldNeedsUpdate = true;
      }
  }
  function rigid(obj, m) {
    obj.position.fromArray(m.xyz);
    if (m.axis) {
      obj.quaternion.setFromAxisAngle(new T.Vector3(...m.axis), m.spin);
      const origin = new T.Vector3(...m.at);
      obj.position.add(origin).sub(origin.clone().applyQuaternion(obj.quaternion));
    }
  }
  function placement(s) {
    if (s.view === "station") {
      for (const { obj, p } of items) rigid(obj, HP.stationPose(s.db, p.n, s.amount));
      return;
    }
    if (s.view === "device") {
      pose(s.pose / 100);
      return;
    }
    const f = s.gap / 100;
    for (const { obj, role, p } of items) {
      let dz = 0;
      if (s.view === "pair" && !role.startsWith("mate-")) {
        if (s.system === "e66") {
          rigid(obj, HP.axialPose(s, role));
          continue;
        }
        if (s.system === "r66") {
          rigid(obj, HP.roundPose(s.db, role, f));
          continue;
        }
        if (s.system === "s68")
          dz = 43 * f * ({ arm: 0.5, tool: -0.5, nut: 0.84, washer: -0.66, bolt: -0.96 }[role] || 0);
        else if (role === "arm") dz = 24 * f;
        else if (role === "tool")
          dz = (p.g === "master" || /^(M3_rear|dex_|agx_|H03_|hood_screw)/.test(p.n) ? -53 : -20) * f;
        else if (role === "R50") dz = 41 * f;
        else if (role === "S63") dz = -69 * f;
      }
      if (role.startsWith("mate-")) {
        const placement = HP.referencePose(s, role === "mate-arm" ? "arm" : "tool");
        dz = placement.dz;
        if (role === "mate-tool" && HP.contact(s, "tool")?.surface)
          obj.rotation.set(0, Math.PI / 2, placement.radians, "ZYX");
        else obj.rotation.z = placement.radians;
      }
      obj.position.z = dz;
    }
    for (const o of sensorKeys) o.visible = s.signal;
  }
  function fit(orient = true) {
    if (!items.length) return;
    const s = current,
      v = direction.clone().normalize();
    let camUp = up.clone();
    if (mode === "face") {
      if (s.view === "station") {
        v.set(0, -1, 0);
        camUp.set(0, 0, 1);
      } else if (s.view === "device") {
        v.copy(direction).normalize();
        v.applyAxisAngle(camUp, Math.PI / 2);
      } else {
        v.set(0, 0, s.side === "arm" ? 1 : -1);
        camUp.set(0, 1, 0);
      }
    }
    if (mode === "side") {
      v.set(1, 0, 0);
      camUp.set(0, 0, 1);
    }
    if (!orient) {
      v.copy(camera.position).sub(orbit.target).normalize();
      camUp = camera.up.clone();
    }
    const x = new T.Vector3().crossVectors(camUp, v).normalize(),
      y = new T.Vector3().crossVectors(v, x).normalize();
    const m = new T.Matrix4().makeBasis(x, y, v).transpose(),
      mt = new T.Matrix4(),
      bb = new T.Box3(),
      pt = new T.Vector3();
    const steps = s.view === "device" ? [0, 0.5, 1] : [null];
    for (const t of steps) {
      if (t != null) pose(t);
      root.updateMatrixWorld(true);
      for (const { obj } of items) {
        mt.multiplyMatrices(m, obj.matrixWorld);
        const a = obj.geometry.attributes.position;
        const stride = Math.max(1, Math.floor(a.count / 5500));
        for (let j = 0; j < a.count; j += stride)
          bb.expandByPoint(pt.fromBufferAttribute(a, j).applyMatrix4(mt));
      }
    }
    if (s.view === "device") placement(s);
    if (s.driver) {
      // Frame the full swept handle so the camera stays still during playback.
      const a = (s.db.axes[s.driver - 1] * Math.PI) / 180;
      for (const side of [-1, 1])
        bb.expandByPoint(
          pt
            .set(
              71.5 * Math.cos(a) - side * 23 * Math.sin(a),
              71.5 * Math.sin(a) + side * 23 * Math.cos(a),
              -18,
            )
            .applyMatrix4(m),
        );
    }
    const c = bb.getCenter(new T.Vector3()).applyMatrix4(m.transpose()),
      dim = bb.getSize(new T.Vector3());
    const w = host.clientWidth || 400,
      h = host.clientHeight || 400,
      ar = w / h;
    const mainDim = Math.max(dim.x / Math.max(1, ar), dim.y * Math.min(1, ar));
    span = Math.max(9, (s.view === "station" ? 0.645 : 0.595) * mainDim);
    if (orient) camera.zoom = 1;
    camera.up.copy(camUp);
    camera.position.copy(c).addScaledVector(v, 4400);
    orbit.target.copy(c);
    camera.lookAt(c);
    orbit.update();
    resize();
  }
  function section(on) {
    for (const mat of matCache.values()) {
      mat.clippingPlanes = on ? [plane] : null;
      mat.needsUpdate = true;
    }
  }
  function drawState(s) {
    if (s.view === "station") return [[s.db.assets[s.open ? "section" : "station"], "sample"]];
    const stack = s.view === "pair",
      body = s.view === "device";
    if (body) {
      const ref = HP.device(s);
      return ref ? [[ref.asset, "device"]] : [];
    }
    const roles = stack ? HP.roles : [s.side];
    if (!roles.every((k) => HP.plate(s, k))) return [];
    const out = roles.map((k) => [s.db.assets[HP.plate(s, k).key], k]);
    if (stack) {
      if (s.driver) out.push([s.db.assets.driver, "driver"]);
      out.push(s.system !== "c05" ? [s.db.assets.bolts, "hardware"] : [s.db.assets.core, "core"]);
      for (const k of roles)
        if (HP.option(s, k)) out.push([s.db.assets[HP.option(s, k)], HP.option(s, k)]);
    }
    if (s.overlays)
      for (const k of roles) {
        const m = HP.contact(s, k);
        if (m && !(s.view === "plate" && HP.option(s, k) === "S63")) out.push([m.asset, "mate-" + k]);
      }
    return out;
  }
  async function load(s, reset = true) {
    const ticket = ++version;
    current = s;
    ready = false;
    const layers = drawState(s);
    host.removeAttribute("data-ready");
    if (root.children.length) root.remove(...root.children);
    items = [];
    joints = [];
    sensorKeys = [];
    render();
    if (!layers.length) {
      notify("unresolved");
      return;
    }
    notify("loading");
    try {
      const assets = await Promise.all(layers.map(([asset]) => fetchAsset(asset)));
      if (ticket !== version) return;
      for (const [i, a] of assets.entries()) {
        const role = layers[i][1];
        if (a.rig.length && s.view === "device") joints = configureRig(a.rig);
        const palm = role === "mate-tool" ? HP.contact(s, "tool")?.link : null;
        for (const raw of a.meshes) {
          if (palm && raw.n !== palm) continue;
          const p = palm ? { ...raw, c: "mating", g: "mating", bone: -1 } : raw;
          if (s.view === "plate" && p.g !== "master" && p.g !== "mating") continue;
          const obj = new T.Mesh(p.geometry, shade(p, s));
          if (s.view === "station" || (s.system === "e66" && p.g === "master")) {
            if (!p.edge) {
              const g = new T.EdgesGeometry(p.geometry, 32);
              const id = s.view === "station" ? "sampleEdge" : "axialEdge";
              if (!matCache.has(id))
                matCache.set(
                  id,
                  new T.LineBasicMaterial({
                    color: 0x092839,
                    opacity: s.view === "station" ? 0.31 : 0.21,
                    transparent: true,
                    depthWrite: false,
                  }),
                );
              p.edge = new T.LineSegments(g, matCache.get(id));
            }
            obj.add(p.edge);
          }
          obj.name = p.n;
          obj.userData.role = role;
          if (p.bone >= 0) obj.matrixAutoUpdate = false;
          if (p.g === "signal") sensorKeys.push(obj);
          root.add(obj);
          items.push({ obj, bone: p.bone, p, role: role === "hardware" ? p.n : role });
        }
      }
      if (s.view === "station") {
        up.set(0, 0, 1);
        direction.set(0.54, -1.65, 0.39);
      } else if (s.view === "device") {
        const dev = HP.device(s);
        up.fromArray(dev.up).normalize();
        direction.fromArray(dev.view).normalize();
      } else {
        up.set(0, 0, 1);
        if (s.driver) {
          const angle = (s.db.axes[s.driver - 1] * Math.PI) / 180;
          direction.set(
            Math.sin(angle) + 0.42 * Math.cos(angle),
            -Math.cos(angle) + 0.42 * Math.sin(angle),
            -0.34,
          );
        } else if (s.system === "e66")
          direction.set(
            s.view === "pair" ? 0 : 0.29,
            -1.52,
            s.view === "pair" ? (s.gap > 35 ? -1.52 : -3.07) : s.side === "arm" ? 3.07 : -3.07,
          );
        else
          direction.set(0.95, -1.54, s.view === "plate" ? (s.side === "tool" ? -2.04 : 2.04) : -1.17);
      }
      if (reset) mode = "iso";
      placement(s);
      section(s.cut && s.view !== "device");
      fit(reset);
      render();
      cleanCache();
      ready = true;
      notify("ok");
      host.dataset.ready = layers.map((v) => v[0][0]).join(",");
    } catch (err) {
      if (ticket === version) {
        notify("error");
        console.warn("Could not display this mesh", err.message);
      }
    }
  }
  function adjust(s, refit = false) {
    if (!ready) return;
    placement(s);
    if (refit) fit(false);
    render();
  }
  function preset(v = "iso") {
    mode = v;
    fit(true);
    render();
  }
  canvas.addEventListener("keydown", (e) => {
    if (e.key === "+" || e.key === "-" || e.key === "=") {
      camera.zoom = HP.clamp(camera.zoom * (e.key === "-" ? 0.89 : 1.12), 0.48, 7);
      camera.updateProjectionMatrix();
      render();
    } else if (e.key.startsWith("Arrow")) {
      e.preventDefault();
      const a =
        e.key === "ArrowUp" || e.key === "ArrowDown"
          ? new T.Vector3(1, 0, 0).applyQuaternion(camera.quaternion)
          : camera.up;
      const d = camera.position
        .sub(orbit.target)
        .applyAxisAngle(a, ["ArrowLeft", "ArrowDown"].includes(e.key) ? 0.15 : -0.15);
      camera.position.copy(d).add(orbit.target);
      orbit.update();
      render();
    } else if (e.key === "Home") preset();
  });
  canvas.addEventListener("dblclick", (e) => {
    if (!ready || current.view !== "pair") return;
    const b = canvas.getBoundingClientRect(),
      x = (2 * (e.clientX - b.left)) / b.width - 1,
      y = 1 - (2 * (e.clientY - b.top)) / b.height;
    const ray = new T.Raycaster();
    ray.setFromCamera({ x, y }, camera);
    const match = ray
      .intersectObjects(root.children)
      .find((h) => h.object.visible && HP.roles.includes(h.object.userData.role));
    if (match) inspect(match.object.userData.role);
  });
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    notify("error");
  });
  canvas.addEventListener("webglcontextrestored", () => {
    if (current) load(current);
  });
  return {
    load,
    adjust,
    preset,
    resize,
    section: (on) => {
      section(on);
      render();
    },
  };
}
