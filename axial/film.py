"""Blender 4.5. Run node web/axial-motion.cjs before this file."""

import math, json, sys
from pathlib import Path
from mathutils import Matrix, Vector
import numpy as np
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from axial.thread import threaded_bolt
from direct import render as studio
from direct.render import s, cam, arm, ground, add, meshpack, mat

dest = Path(__file__).resolve().parents[1] / "build/e66"
frames = json.loads((dest / "motion.json").read_text())
out = dest / ("proof" if "--proof" in sys.argv else "frames")
out.mkdir(parents=True, exist_ok=True)
s.cycles.samples = 12 if "--proof" in sys.argv else 36
s.cycles.max_bounces = 4
s.render.use_persistent_data = True
s.render.resolution_x = 1440
s.render.resolution_y = 960
s.render.fps = 60
s.cycles.use_animated_seed = False
if s.cycles.device == "GPU":
    s.cycles.denoiser = "OPTIX"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.compression = 18
s.view_settings.exposure = -0.62
s.frame_start = 1
s.frame_end = len(frames)
tool = mat("Porcelain", (0.656, 0.675, 0.652), 0.42, 0.30)
dark = mat("Gunmetal", (0.042, 0.055, 0.070), 0.77, 0.25)
silver = mat("Nut", (0.45, 0.51, 0.59), 0.8, 0.28)


def create(label, color, v, f):
    before = set(s.objects)
    add(label, color, v, f)
    return next(iter(set(s.objects) - before))


def at(v):
    return Vector(v) * 0.001


base = 12.66
screws = []
mirror = np.diag([1.0, -1.0, -1.0])
for k in ("A01", "T02", "bolts"):
    for label, group, v, f in meshpack("e66", k):
        if group == "bolt":
            t = math.radians([345, 75, 165, 255][int(label[-1]) - 1])
            center = np.array([32.5 * math.cos(t), -32.5 * math.sin(t), 0])
            v, f = threaded_bolt(v, f, center @ mirror)
            screws.append((create(label, dark, v @ mirror - center, f), center))
        elif group == "nut":
            create(label, silver, v @ mirror + [0, 0, base], f)
        else:
            obj = create(
                label, arm if k == "A01" else tool, v @ mirror + [0, 0, base], f
            )
            if k == "T02":
                top = obj


def pose(q):
    # The local Z axis is inverted in the studio view. Bolt rotation follows it.
    top.location.z = q["separation"] * 0.001
    for bolt, c in screws:
        bolt.location = at(c + [0, 0, base + q["travel"] + q["separation"]])
        bolt.rotation_euler[2] = -q["spin"]
    p = q["phase"]
    u = math.sin(math.pi * p) ** 2
    yaw = 0.17 * math.sin(2 * math.pi * p) + 0.23 * u
    elevation = math.radians(77 - 45 * u)
    target = np.array([0, 0, 12.6 + 0.47 * q["separation"] + 0.42 * q["travel"]])
    eye = target + 415 * np.array(
        [
            math.sin(yaw) * math.cos(elevation),
            -math.cos(yaw) * math.cos(elevation),
            math.sin(elevation),
        ]
    )
    cam.location = at(eye)
    studio.point(cam, at(target))
    cam.data.ortho_scale = (131 + 32 * u) * 0.001


print("E66 frames", len(frames), flush=True)
for q in frames:
    i = q["frame"]
    if "--proof" in sys.argv and i not in [1, 82, 138, 174, 229, 310, 418]:
        continue
    name = out / f"{i:04d}.png"
    if name.exists() and name.stat().st_size > 10000 and "--resume" in sys.argv:
        continue
    pose(q)
    s.render.filepath = str(name)
    bpy.ops.render.render(write_still=True)
    print("Frame complete", i, flush=True)
