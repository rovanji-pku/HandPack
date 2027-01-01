"""Catalogue still, Blender 4.5. Source geometry comes from the CAD build."""

from pathlib import Path
import math, json
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
L = ROOT / "library"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "OPTIX"
    if any(q.use for q in prefs.devices):
        s.cycles.device = "GPU"
except Exception:
    pass
s.cycles.samples = 48
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = -0.72
s.world = bpy.data.worlds.new("Studio")
s.world.color = (0.13, 0.18, 0.255)
cache = {}


def mat(name, rgb, metal=0.68, rough=0.32):
    if name in cache:
        return cache[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    cache[name] = m
    return m


base = mat("charcoal", (0.022, 0.032, 0.046), 0.25, 0.41)
teal = mat("sea", (0.038, 0.305, 0.299), 0.74, 0.295)
copper = mat("copper", (0.825, 0.315, 0.076), 0.7, 0.255)
titan = mat("alloy", (0.345, 0.415, 0.476), 0.79, 0.29)
blue = mat("blue", (0.11, 0.196, 0.286), 0.78, 0.292)
dark = mat("dark", (0.048, 0.078, 0.108), 0.6, 0.345)
pale = mat("palladium", (0.7, 0.67, 0.62), 0.76, 0.325)
black = mat("leads", (0.015, 0.024, 0.03), 0.06, 0.57)


def material(q):
    if q["g"] == "signal":
        return copper if q["c"] in ("feed", "power") else black
    if q["g"] == "collar":
        return copper
    if q["c"] in ["steel", "silver", "17-4"]:
        return titan
    if q["c"] in ["graph", "rubber", "dark", "glass"]:
        return dark
    if q["c"] == "arm":
        return blue
    if q["c"] == "tool":
        return teal
    return blue


def create(q, m, transform):
    p = q["v"]
    t = q["t"]
    me = bpy.data.meshes.new(q["n"])
    me.from_pydata(
        [p[i : i + 3] for i in range(0, len(p), 3)],
        [],
        [t[i : i + 3] for i in range(0, len(t), 3)],
    )
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00018)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.calc_face_angle(3.14) < 0.52
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(q["n"], me)
    s.collection.objects.link(obj)
    obj.matrix_world = Matrix.Scale(0.001, 4) @ transform
    me.materials.append(m)
    if len(t) > 380:
        bev = obj.modifiers.new("Light edge", "BEVEL")
        bev.width = 0.085
        bev.segments = 3
        bev.limit_method = "ANGLE"
        bev.angle_limit = 0.6
        bev.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")


def layer(k):
    p = (
        L / "examples/core.json"
        if k == "core"
        else L / ("arms" if k.startswith("A") else "tools") / k / "preview.json"
    )
    return json.loads(p.read_text(encoding="utf8"))


def placement(parts, x, y, angle, flip=True, color=None):
    r = Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Rotation(
        math.pi if flip else 0, 4, "X"
    )
    z = min((-1 if flip else 1) * v for q in parts for v in q["v"][2::3])
    at = Matrix.Translation((x, y, 0.012 - z)) @ r
    for q in parts:
        create(q, color or material(q), at)


placement(layer("A49") + layer("core") + layer("T38P"), -112, -15, 19)
for k, x, y, deg, m in [
    ("T49", -14, -55, 15, pale),
    ("T38", 77, -48, 27, teal),
    ("T23W", -18, 37, -16, blue),
    ("T40B", 73, 44, 15, titan),
]:
    placement([layer(k)[0]], x, y, deg, True, m)
bpy.ops.mesh.primitive_plane_add(size=5, location=(0, 0, 0))
bpy.context.object.data.materials.append(base)


def point(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def lamp(at, w, h, p, color):
    bpy.ops.object.light_add(type="AREA", location=at)
    o = bpy.context.object
    o.data.shape = "RECTANGLE"
    o.data.size = w
    o.data.size_y = h
    o.data.energy = p
    o.data.color = color
    point(o, (-0.02, 0, 0.025))


lamp((-0.19, -0.2, 0.33), 0.30, 0.14, 3.6, (1, 0.88, 0.77))
lamp((0.12, 0.16, 0.2), 0.35, 0.07, 2.05, (0.72, 0.9, 1))
lamp((-0.34, 0.08, 0.085), 0.05, 0.26, 1.9, (0.48, 0.82, 1.0))
lamp((0.24, -0.24, 0.20), 0.18, 0.11, 2.3, (0.98, 0.98, 1.0))
lamp((-0.04, -0.13, 0.065), 0.019, 0.065, 0.11, (0.98, 0.56, 0.26))
bpy.ops.object.camera_add(location=(0.042, -0.425, 0.515))
cam = bpy.context.object
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.355
cam.data.clip_start = 0.001
point(cam, (-0.018, -0.005, 0.012))
s.camera = cam
s.render.resolution_x = 1840
s.render.resolution_y = 948
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 94
s.render.filepath = str(ROOT / "studio.jpg")
bpy.ops.render.render(write_still=True)
