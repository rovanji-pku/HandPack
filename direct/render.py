"""Blender 4.5. R66 + S68, no external manufacturer models required."""

import sys
import bpy, bmesh, math, json, gzip, struct, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

out = Path(__file__).resolve().parent
P = out.parent / "docs"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
try:
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "OPTIX"
    pref.refresh_devices()
    for d in pref.devices:
        d.use = d.type == "OPTIX"
    if any(d.use for d in pref.devices):
        s.cycles.device = "GPU"
except TypeError:
    pass
s.cycles.samples = 56
s.cycles.max_bounces = 6
s.cycles.use_denoising = True
s.world = bpy.data.worlds.new("Room")
s.world.color = (0.22, 0.27, 0.34)
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = -0.48


def mat(label, color, metal=0.3, rough=0.32):
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    return m


arm = mat("Ink", (0.034, 0.092, 0.124), 0.62)
tool = mat("Chalk", (0.73, 0.733, 0.685), 0.38)
steel = mat("Steel", (0.08, 0.105, 0.132), 0.82, 0.27)
brass = mat("Nut", (0.80, 0.42, 0.13), 0.76, 0.26)
ground = mat("Graphite", (0.026, 0.038, 0.05), 0.13, 0.54)


def meshpack(tag, k):
    b = gzip.decompress((P / "meshes" / (tag + "-" + k + ".hpm")).read_bytes())
    n = struct.unpack_from("<I", b, 4)[0]
    start = n + 8
    d = json.loads(b[8:start])
    for p in d["parts"]:
        v = (
            np.frombuffer(b, "<i2", offset=start + p["offset"], count=p["v"] * 3)
            .reshape(-1, 3)
            .astype(float)
            / d["scale"]
        )
        f = np.frombuffer(
            b,
            "<u2" if p["width"] == 2 else "<u4",
            offset=start + p["faces"],
            count=p["t"] * 3,
        ).reshape(-1, 3)
        yield p["n"], p["g"], v, f


def add(name, mat, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata((v * 0.001).tolist(), [], f.tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0000001)
    bm.normal_update()
    for a in bm.faces:
        a.smooth = True
    for e in bm.edges:
        e.smooth = e.calc_face_angle(3.14) < 0.60
    bm.to_mesh(me)
    bm.free()
    q = bpy.data.objects.new(name, me)
    s.collection.objects.link(q)
    q.data.materials.append(mat)
    if "--wrists" in sys.argv or "--fit" not in sys.argv:
        # Keep the supplier-side pockets on their actual tessellation. A
        # geometry bevel can distort very narrow coplanar triangles.
        return
    bevel = q.modifiers.new("Light edge roll", "BEVEL")
    bevel.width = 0.000083
    bevel.segments = 3
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = 0.67
    bevel.harden_normals = True
    q.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")


def stack(tag, a, b, x, y, deg, gap=0):
    rows = []
    R = np.array(
        Matrix.Rotation(math.radians(deg), 3, "Z") @ Matrix.Rotation(math.pi, 3, "X")
    )
    for k in (a, b, "bolts"):
        for name, g, v, f in meshpack(tag, k):
            material = (
                arm if k == a else tool if k == b else brass if g == "nut" else steel
            )
            if k == b:
                v[:, 2] -= gap
            if g == "bolt" and gap:
                angle = math.radians([30, 150, 210, 330][int(name[-1]) - 1])
                sl = math.radians(10)
                v += (
                    np.array(
                        [
                            math.cos(angle) * math.cos(sl),
                            math.sin(angle) * math.cos(sl),
                            -math.sin(sl),
                        ]
                    )
                    * gap
                    * 0.65
                )
                v[:, 2] -= gap
            rows.append((name, material, v @ R.T, f))
    z = -min(v[:, 2].min() for _, _, v, _ in rows)
    for name, m, v, f in rows:
        add(name, m, v + [x, y, z + 0.005], f)


def point(obj, aim):
    obj.rotation_euler = (
        (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def softbox(v, w, h, e, color):
    bpy.ops.object.light_add(type="AREA", location=v)
    ob = bpy.context.object
    ob.data.shape = "RECTANGLE"
    ob.data.size = w
    ob.data.size_y = h
    ob.data.energy = e
    ob.data.color = color
    point(ob, (0, 0, 0.02))


softbox((-0.15, -0.22, 0.33), 0.24, 0.17, 2.18, (1, 0.93, 0.82))
softbox((0.15, 0.21, 0.24), 0.32, 0.07, 3.36, (0.72, 0.92, 1))
softbox((-0.27, 0.03, 0.09), 0.09, 0.25, 1.45, (0.44, 0.85, 1.0))
softbox((0.22, -0.22, 0.08), 0.1, 0.19, 1.20, (1, 0.78, 0.57))
bpy.ops.mesh.primitive_plane_add(size=5, location=(0, 0, 0))
bpy.context.object.data.materials.append(ground)
bpy.ops.object.camera_add(location=(0.03, -0.53, 0.38))
cam = bpy.context.object
s.camera = cam
cam.data.type = "ORTHO"
cam.data.clip_start = 0.001
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 95
s.render.resolution_percentage = 100


def render(name, w, h, scale, eye, aim):
    s.render.resolution_x = w
    s.render.resolution_y = h
    cam.location = eye
    cam.data.ortho_scale = scale
    point(cam, aim)
    s.render.filepath = str(out / name)
    bpy.ops.render.render(write_still=True)


def fit_photo():
    # Read the actual two binary print meshes. The nut and screw come
    # from the same hardware data used in the assembled R66 viewer.
    def zrot(deg):
        return np.array(Matrix.Rotation(math.radians(deg), 3, "Z"))

    def printed(k):
        path = out / "fit" / ("R66_long_" + k + ".stl")
        t = np.fromfile(
            path, dtype=[("n", "<3f4"), ("v", "<9f4"), ("extra", "<u2")], offset=84
        )
        v = t["v"].reshape(-1, 3).astype(float)
        return v, np.arange(len(v)).reshape(-1, 3)

    flip = np.diag([1.0, -1.0, -1.0])

    def place(label, m, geo, alpha, xyz):
        v, f = geo
        add(label, m, v @ zrot(alpha).T + xyz, f)

    a, af = printed("key")
    b, bf = printed("pocket")
    place("Long key", arm, (a, af), 68, [-34.0, 0.0, 0.005])
    place("Socket", tool, (b @ flip.T, bf), -65, [0.0, 1.0, 10.005])
    place("Joined key", arm, (a, af), -77, [34.0, 0.0, 0.005])
    place("Joined socket", tool, (b, bf), -77, [34.0, 0.0, 11.005])
    for n, g, v, f in meshpack("r66", "bolts"):
        if not n.endswith("_1"):
            continue
        v = (v @ zrot(-30).T - [23.5, 0, 0]) @ flip.T
        if g == "nut":
            place("Square nut", brass, (v, f), 68, [-34.0, 0.0, 11.005])
        place(
            "Installed " + g,
            brass if g == "nut" else steel,
            (v, f),
            -77,
            [34.0, 0.0, 11.005],
        )
    render("fit/stations.jpg", 1728, 768, 0.110, (0.018, -0.192, 0.167), (0, 0, 0.009))


def wrist_photos():
    s.view_settings.exposure = -0.92
    marine = mat("C05 green", (0.020, 0.172, 0.182), 0.52, 0.33)
    porcelain = mat("Pearl silver", (0.53, 0.565, 0.57), 0.57, 0.31)
    for m in [marine, porcelain]:
        nodes = m.node_tree.nodes
        edge = nodes.new("ShaderNodeBevel")
        edge.inputs["Radius"].default_value = 0.000063
        edge.samples = 5
        m.node_tree.links.new(
            edge.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"]
        )
    # Same camera and scale across both mounting choices.
    for name, rows in [
        ("h2", [("r66", "T12"), ("r66", "T24")]),
        ("h6", [("c05", "T20"), ("c05", "T20D")]),
    ]:
        for i, (tag, k) in enumerate(rows):
            if tag == "r66":
                f0 = next((out / "print").glob("*_" + k + ".stl"))
            else:
                f0 = out.parent / "adapters" / "library" / "tools" / k / "plate.stl"
            t = np.fromfile(
                f0, dtype=[("n", "<3f4"), ("v", "<9f4"), ("extra", "<u2")], offset=84
            )
            v = t["v"].reshape(-1, 3).astype(float)
            f = np.arange(len(v)).reshape(-1, 3)
            if tag == "c05":
                v = v @ np.diag([1.0, -1.0, -1.0])
            v[:, 2] -= v[:, 2].min()
            a = 38.1 if tag == "r66" else 44.2
            add(
                k,
                porcelain if tag == "r66" else marine,
                v + [a * (2 * i - 1), 0, 0.006],
                f,
            )
        render(
            "../adapters/" + name + "-seats.jpg",
            1728,
            812,
            0.178,
            (0, -0.164, 0.256),
            (0, 0, 0.008),
        )
        for item in list(s.objects):
            if (
                item.type == "MESH"
                and item.data.materials
                and item.data.materials[0] != ground
            ):
                bpy.data.objects.remove(item, do_unlink=True)


if __name__ == "__main__":
    if "--wrists" in sys.argv:
        wrist_photos()
    elif "--fit" in sys.argv:
        fit_photo()
    else:
        s.view_settings.exposure = -0.67
        for m in [tool, arm, steel, brass]:
            nodes = m.node_tree.nodes
            edge = nodes.new("ShaderNodeBevel")
            edge.inputs["Radius"].default_value = 0.000075
            edge.samples = 5
            m.node_tree.links.new(
                edge.outputs["Normal"], nodes.get("Principled BSDF").inputs["Normal"]
            )
        stack("r66", "A01", "T02", -88, -10, 9)
        stack("r66", "A03", "T21", 0, 3, 22, 25)
        stack("r66", "A05", "T22", 88, -7, -15)
        render("studio.jpg", 1840, 916, 0.285, (0.032, -0.53, 0.374), (0, 0, 0.022))
        for item in list(s.objects):
            if (
                item.type == "MESH"
                and item.data.materials
                and item.data.materials[0] != ground
            ):
                bpy.data.objects.remove(item, do_unlink=True)
        stack("s68", "A01", "T02", -49, 0, 0)
        stack("r66", "A01", "T02", 51, 0, 0)
        render("comparison.jpg", 1640, 876, 0.217, (0, -0.05, 0.63), (-0.004, 0, 0.016))
