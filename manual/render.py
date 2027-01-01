"""Blender 4.5, background mode. The browser and the studio share the same CAD tessellation."""

import json, base64, math
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).parent
data = json.loads(
    (ROOT / "index.html")
    .read_text(encoding="utf8")
    .split('id="geometry">', 1)[1]
    .split("</script>", 1)[0]
)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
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
s.cycles.samples = 40
s.cycles.use_denoising = True
s.cycles.max_bounces = 6
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Dusk")
s.view_settings.exposure = -1.05
s.world.color = (0.16, 0.20, 0.28)


def material(name, color, metal, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    return m


mats = {
    "A": material("Atlantic", (0.027, 0.115, 0.156), 0.42, 0.29),
    "T": material("Bone", (0.70, 0.71, 0.66), 0.20, 0.33),
    "bolt": material("Black nickel", (0.14, 0.18, 0.21), 0.85, 0.2),
    "washer": material("Copper", (0.93, 0.35, 0.085), 0.78, 0.24),
    "nut": material("Brass", (0.89, 0.52, 0.18), 0.82, 0.23),
}
floor = material("Basalt", (0.031, 0.044, 0.058), 0.28, 0.38)
bpy.ops.mesh.primitive_plane_add(size=14)
bpy.context.object.data.materials.append(floor)


def point(o, v):
    o.rotation_euler = (Vector(v) - o.location).to_track_quat("-Z", "Y").to_euler()


def lamp(pos, size, height, power, color):
    bpy.ops.object.light_add(type="AREA", location=pos)
    o = bpy.context.object
    o.data.shape = "RECTANGLE"
    o.data.size = size
    o.data.size_y = height
    o.data.energy = power
    o.data.color = color
    point(o, (0, 0, 0.03))


lamp((-0.21, -0.18, 0.34), 0.32, 0.15, 3.2, (1, 0.91, 0.82))
lamp((0.12, 0.21, 0.24), 0.42, 0.07, 4.8, (0.66, 0.86, 1))
lamp((0.30, -0.12, 0.075), 0.08, 0.15, 1.4, (0.91, 0.97, 1))
lamp((-0.24, 0.025, 0.07), 0.06, 0.18, 1.1, (0.42, 0.84, 1))
buffers = {}


def part(k, pos, angle, flip=False):
    if k not in buffers:
        v, f = [
            np.frombuffer(base64.b64decode(raw), dtype=d).reshape(-1, 3)
            for raw, d in zip(data["parts"][k], ["<i2", "<u2"])
        ]
        m = bpy.data.meshes.new(k)
        m.from_pydata((v / 500000).tolist(), [], f.tolist())
        m.update()
        bm = bmesh.new()
        bm.from_mesh(m)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0000005)
        for face in bm.faces:
            face.smooth = True
        for e in bm.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(0) < 0.44
        bm.to_mesh(m)
        bm.free()
        m.update()
        m.materials.append(mats[k if k in mats else k[0]])
        buffers[k] = m
    o = bpy.data.objects.new(k, buffers[k])
    s.collection.objects.link(o)
    o.location = Vector(pos) * 0.001
    o.rotation_euler = (math.pi if flip else 0, 0, math.radians(angle))
    mod = o.modifiers.new("Edge catchlight", "BEVEL")
    mod.width = 0.00016
    mod.segments = 3
    mod.limit_method = "ANGLE"
    mod.harden_normals = True


def stack(x, y, z, a, t, angle, gap):
    part(a, (x, y, z + gap), angle)
    part(t, (x, y, z), angle)
    for u, v in data["ears"]:
        for k, dz in [
            ("nut", gap * 1.37),
            ("bolt", -gap * 0.48),
            ("washer", -gap * 0.18),
        ]:
            pos = Vector((x, y, z + dz)) + Matrix.Rotation(
                math.radians(angle), 3, "Z"
            ) @ Vector((u, v, 0))
            part(k, pos, angle)


stack(-120, 5, 14.8, "A01", "T02", -17, 0)
stack(0, 0, 36, "A03", "T03", 27, 41)
part("T06", (119, 6, 0), -19, True)
bpy.ops.object.camera_add(location=(0, -0.55, 0.439))
cam = bpy.context.object
s.camera = cam
point(cam, (0, 0, 0.047))
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.38
s.render.resolution_x = 2160
s.render.resolution_y = 936
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 96
s.render.filepath = str(ROOT / "studio.jpg")
bpy.ops.render.render(write_still=True)
