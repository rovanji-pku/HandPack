"""Blender 4.5 studio views. All solids come from the published assembly meshes."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from direct import render as studio
from direct.render import (
    bpy,
    Matrix,
    math,
    np,
    s,
    arm,
    steel,
    ground,
    mat,
    meshpack,
    add,
)

tool = mat("Alabaster", (0.68, 0.684, 0.635), 0.46, 0.34)
dark = mat("Black oxide", (0.040, 0.052, 0.065), 0.75, 0.31)
alloy = mat("Bright steel", (0.49, 0.53, 0.58), 0.83, 0.27)
s.view_settings.exposure = -0.67
s.cycles.samples = 72 if "--draft" not in sys.argv else 16
if "--draft" not in sys.argv and "--sample" not in sys.argv:
    for m in [tool, arm, dark, alloy]:
        n = m.node_tree.nodes
        edge = n.new("ShaderNodeBevel")
        edge.inputs["Radius"].default_value = 0.000062
        edge.samples = 5
        m.node_tree.links.new(
            edge.outputs["Normal"], n.get("Principled BSDF").inputs["Normal"]
        )


def group(a, b, x, y, yaw=0, gap=0, show_arm=False, tag="e66"):
    rot = Matrix.Rotation(math.radians(yaw), 3, "Z")
    if not show_arm:
        rot = rot @ Matrix.Rotation(math.pi, 3, "X")
    rows = []
    for k in (a, b, "bolts"):
        for label, role, v, f in meshpack(tag, k):
            if k == b:
                v[:, 2] -= gap
            if role == "bolt" and gap:
                v[:, 2] -= gap + 22
            color = (
                arm
                if k == a
                else (
                    tool
                    if k == b
                    else dark if role == "bolt" or label == "bolt" else alloy
                )
            )
            rows.append((label, color, v @ np.array(rot).T, f))
    bottom = min(v[:, 2].min() for _, _, v, _ in rows)
    for label, col, v, f in rows:
        add(label, col, v + [x, y, 0.004 - bottom], f)


def frame(name, w, h, scale, eye, aim):
    prefix = "../axial/" if "--draft" not in sys.argv else "../build/"
    studio.render(prefix + name + ".jpg", w, h, scale, eye, aim)
    for item in list(s.objects):
        if (
            item.type == "MESH"
            and item.data.materials
            and item.data.materials[0] != ground
        ):
            bpy.data.objects.remove(item, do_unlink=True)


def sample_photo():
    for label, g, v, f in meshpack("e66", "station"):
        if label not in ("key", "socket"):
            continue
        axis = math.pi if label == "key" else 0.0
        angle = -0.50 if label == "key" else 0.42
        x = -29 if label == "key" else 0
        m = Matrix.Rotation(angle, 3, "Z") @ Matrix.Rotation(axis, 3, "X")
        u = (v + [4.55, 0, 0]) @ np.array(m).T
        add(
            label, arm if label == "key" else tool, u + [x, 1, 0.005 - u[:, 2].min()], f
        )
    for label, g, v, f in meshpack("e66", "section"):
        m = Matrix.Rotation(-0.12, 3, "Z")
        u = (v + [4.55, 0, 0]) @ np.array(m).T
        material = dict(key=arm, socket=tool, screw=dark, nut=studio.brass)[label]
        add(label, material, u + [29, -5, 10.005], f)
    frame("fit/sample", 1728, 770, 0.096, (0.017, -0.18, 0.134), (0, 0, 0.008))


if __name__ == "__main__":
    if "--sample" in sys.argv:
        sample_photo()
    else:
        group("A01", "T02", -49, 0, tag="s68")
        group("A01", "T02", 48, 0)
        frame("comparison", 1780, 920, 0.211, (0, -0.05, 0.63), (-0.003, 0, 0.013))
        group("A01", "T02", 0, 0)
        frame("face", 1240, 1120, 0.091, (0, -0.036, 0.56), (0, 0, 0.014))
        group("A01", "T02", -86, -9, 0)
        group("A03", "T21", 0, 1, 13, 19)
        group("A05", "T22", 86, -7, -9)
        frame("studio", 1960, 940, 0.278, (0.011, -0.55, 0.435), (0, 0, 0.024))
        group("A01", "T02", -43, 0, 0)
        group("A01", "T02", 43, 1, 0, show_arm=True)
        frame("faces", 1760, 894, 0.18, (0, -0.122, 0.36), (0, 0, 0.012))
