"""Render selection cards from the exact display assets. Blender 4.5, background."""

import bpy, bmesh, struct, gzip, json, math, sys, os
import numpy as np
from pathlib import Path
from mathutils import Quaternion, Vector, Matrix

site = Path(__file__).resolve().parents[1] / "docs"
out = site / "thumbs"
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.render.film_transparent = True
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    if any(d.use for d in prefs.devices):
        s.cycles.device = "GPU"
except TypeError:
    pass
s.cycles.samples = 15
s.cycles.use_denoising = True
s.cycles.max_bounces = 4
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = -0.5
s.world = bpy.data.worlds.new("Softbox")
s.world.color = (0.2, 0.265, 0.33)
s.render.resolution_x = 256
s.render.resolution_y = 256
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "WEBP"
s.render.image_settings.color_mode = "RGBA"
s.render.image_settings.quality = 87
bpy.ops.object.camera_add(location=(0, 0, 2.7))
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.13
s.camera = cam


def light(p, size, e, c):
    bpy.ops.object.light_add(type="AREA", location=p)
    o = bpy.context.object
    o.rotation_euler = (-Vector(p)).to_track_quat("-Z", "Y").to_euler()
    o.data.shape = "RECTANGLE"
    o.data.size = size
    o.data.size_y = size * 0.66
    o.data.energy = e
    o.data.color = c


light((-0.7, 1, 1.55), 1.5, 48, (1, 0.94, 0.86))
light((1, 1.35, -0.35), 1.25, 57, (0.62, 0.84, 1))
light((0.92, -0.53, 0.6), 0.9, 13, (0.81, 0.94, 1))
light((-0.85, -1.0, -0.65), 0.65, 18, (0.64, 0.82, 1))
mats = {}
for n, color, met in [
    ("ceramic", (0.57, 0.642, 0.70), 0.34),
    ("ivory", (0.85, 0.75, 0.52), 0.37),
    ("sea", (0.028, 0.31, 0.295), 0.47),
    ("deep", (0.063, 0.114, 0.17), 0.43),
    ("arm", (0.082, 0.225, 0.38), 0.67),
    ("tool", (0.035, 0.34, 0.322), 0.62),
    ("dark", (0.04, 0.066, 0.096), 0.28),
]:
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = met
    bs.inputs["Roughness"].default_value = 0.34
    mats[n] = m


def load(src):
    b = gzip.decompress(src.read_bytes())
    l = struct.unpack_from("<I", b, 4)[0]
    a = json.loads(b[8 : 8 + l])
    bones = []
    for j in a["parts"][0].get("rig", []):
        x, y, z, w = j["q"]
        m = Matrix.Translation(j["at"]) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()
        axis = Vector(j["axis"])
        q = 0.84 * j["moves"][0] + 0.16 * j["moves"][1]
        if j["kind"] == "prismatic":
            m = m @ Matrix.Translation(axis * q)
        elif abs(q) > 1.0e-8:
            m = m @ Matrix.Rotation(q, 4, axis)
        bones.append(bones[j["p"]] @ m if j["p"] >= 0 else m)
    for p in a["parts"]:
        if p["g"] not in ("body", "master"):
            continue
        v = (
            np.frombuffer(b, offset=8 + l + p["offset"], count=p["v"] * 3, dtype="<i2")
            .reshape(-1, 3)
            .astype(float)
            / a["scale"]
        )
        f = np.frombuffer(
            b,
            offset=8 + l + p["faces"],
            count=p["t"] * 3,
            dtype="<u2" if p["width"] == 2 else "<u4",
        ).reshape(-1, 3)
        if p.get("bone", -1) >= 0:
            m = np.array(bones[p["bone"]])
            v = v @ m[:3, :3].T + m[:3, 3]
        yield v, f, p["c"]


def render(name, file, up, eye):
    z = Vector(eye).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    b = np.array([x, y, z])
    layers = [(v @ b.T, f, c) for v, f, c in load(site / "meshes" / file)]
    vv = np.vstack([v for v, f, c in layers])
    ctr = 0.5 * (vv.min(0) + vv.max(0))
    sc = np.max(np.ptp(vv[:, :2], axis=0))
    obs = []
    for v, f, c in layers:
        me = bpy.data.meshes.new(name)
        me.from_pydata(((v - ctr) / sc).tolist(), [], f.tolist())
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00001)
        for poly in bm.faces:
            poly.smooth = True
        for e in bm.edges:
            e.smooth = e.calc_face_angle(3.14) < 0.69
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats.get(c, mats["deep"]))
        ob = bpy.data.objects.new(name, me)
        s.collection.objects.link(ob)
        obs.append(ob)
        if not name.startswith("device"):
            bevel = ob.modifiers.new("Edge", "BEVEL")
            bevel.width = 0.0019
            bevel.segments = 2
            bevel.limit_method = "ANGLE"
            bevel.angle_limit = 0.64
            ob.modifiers.new("Normal", "WEIGHTED_NORMAL")
    s.render.filepath = str(out / (name + ".webp"))
    bpy.ops.render.render(write_still=True)
    for ob in obs:
        bpy.data.meshes.remove(ob.data, do_unlink=True)
    print("Finished", name, flush=True)


def read(key):
    return json.loads((site / (key + ".json")).read_text(encoding="utf8"))


jobs = []
for r in read("devices"):
    jobs.append(("device-" + r["id"], r["asset"][0], r["up"], r["view"]))
for mode in ["c05", "e66", "r66", "s68"]:
    db = read(mode)
    for k, p in db["families"].items():
        jobs.append(
            (
                mode + "-" + k,
                db["assets"][k][0],
                [0, 0, 1],
                [0.8, -1.38, 1.85 if k[0] == "A" else -1.85],
            )
        )
wanted = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
for job in jobs:
    if wanted and job[0] not in wanted:
        continue
    render(*job)
