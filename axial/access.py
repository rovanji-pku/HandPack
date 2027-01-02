"""Plan service order around actual wrist projections. Measurements are in mm."""

from pathlib import Path
import argparse, math, csv, json
import numpy as np
import trimesh as tm
from .references import jobs, placed, bmesh, read, ProcessPoolExecutor, registered
from .parts import (
    ROOT,
    R,
    BY_ID,
    ANGLES,
    HEAD_PLANE,
    HEAD_R,
    site,
    hardware,
    cyl,
    rot,
    offset,
    xy,
)
from .verify import load, overlap, EPS
from .driver import STAGE, sweep_shape
from manual.surface_fit import shaft_distance
from manual.coverage import LIMITS
from adapters.source.mesh_check import move, overlap as mesh_hit
import sys

sys.path.insert(0, str(ROOT.parent / "adapters/source"))
from oem_check import getbody, orient, selected


def method(k):
    if k.startswith("A"):
        return "nut-first"
    if k in LIMITS:
        return "gauge"
    if k == "T02":
        return "short-key"
    if BY_ID[k]["mode"] in ("nut", "cross"):
        return "plate-first"
    return "device-first"


def swept_key_hits(m):
    # Clip the original reference triangles against the complete +/-32°
    # handle envelope. This also checks open visual shells without filling them.
    slope = math.tan(math.radians(32))
    sides = [
        ([0, 0, 1], -22.25),
        ([0, 0, -1], 10.15),
        ([1, 0, 0], -1.7),
        ([-1, 0, 0], 50),
        ([slope, 1, 0], -3.1),
        ([slope, -1, 0], -3.1),
    ]
    n = 0
    for theta in ANGLES:
        q = (
            m.copy()
            .apply_transform(
                tm.transformations.rotation_matrix(-math.radians(theta), [0, 0, 1])
            )
            .apply_translation([-R, 0, 0])
        )
        for normal, val in sides:
            if not len(q.faces):
                break
            p = np.asarray(normal, float)
            q = tm.intersections.slice_mesh_plane(q, p, val * p / (p @ p))
        n += len(q.faces)
    return n


def inspect(k, name, m):
    # Projection is a conservative tool envelope. The insertion test
    # checks the stationary screw in 3D against the same registration.
    points = [xy(R, t) for t in ANGLES]

    def margin(zmin, zmax, radius):
        x = shaft_distance(m, points, zmin, zmax)
        return round(x - radius, 4) if math.isfinite(x) else None

    full = margin(-29.5, HEAD_PLANE, HEAD_R)
    long = margin(-66.0, -8.32, 1.6)
    pre = margin(HEAD_PLANE - 3 - STAGE, HEAD_PLANE, HEAD_R)
    stem = margin(-22.25, -8.32, 1.6)
    sectors = swept_key_hits(m) if k == "T02" else None
    clear = lambda x: x is None or x >= 0.08
    rule = method(k)
    if rule == "short-key":
        assert clear(pre) and clear(stem) and sectors == 0, (
            k,
            name,
            pre,
            stem,
            sectors,
        )
    if rule == "device-first":
        assert clear(full) and clear(long), (k, name, full, long)
    return dict(
        plate=k,
        reference=name,
        sequence=rule,
        full_head_margin=full,
        long_bit_margin=long,
        prestaged_head_margin=pre,
        short_tip_margin=stem,
        short_handle_triangle_hits=sectors,
    )


def trial(job):
    name, k, sign, v = placed(job)
    if sign == 1:
        return None
    if isinstance(v, tm.Trimesh):
        m = v
    else:
        m = bmesh(v)
    if k == "T02" and not isinstance(v, tm.Trimesh):
        for theta in ANGLES:
            for q in (
                sweep_shape(),
                cyl(1.6, -22.25, -8.32),
                cyl(HEAD_R, -21.7, HEAD_PLANE),
            ):
                assert overlap(site(q, theta), v) < EPS
    return inspect(k, name, m)


def adjacent(case, folder):
    # Additional parts in the original neutral poses. Review separately from
    # the selected mounting solid. Do not infer clearance throughout motion.
    which = case["id"]
    k = case["plate"]
    index = {"Pro_Right": [31, 35, 36, 37, 38], "Pro_Left": [35, 39, 30, 31, 32]}
    digest, body = getbody(folder, case["file"])
    assert digest == case["sha256"]
    if which in index:
        ids = index[which]
        k = "T23"
        z = -10
    elif which.endswith("-ring"):
        k = "T13" if "h6" in which else "T12"
        ids = case["solids"] + ([12] if "w0611" in which else [])
        z = -11.4
    elif which == "full_ry-h2-w0611":
        k = "T24"
        ids = [12]
        z = -11.4
    else:
        raise ValueError(which)
    s = offset(rot(orient(selected(body, ids), case), BY_ID[k]["clock"]), z=z)
    out = inspect(k, which + " / adjacent", bmesh(s))
    near = offset(s, z=-0.005)
    seat = overlap(load(k), near)
    fast = max(overlap(x, near) for x in hardware().values())
    assert max(seat, fast) < EPS, (which, seat, fast)
    out.update(extra_plate_hit_mm3=round(seat, 7), extra_screw_hit_mm3=round(fast, 7))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("parts", "hands", "surfaces"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--arm-cache", type=Path)
    parser.add_argument("--tool-cache", type=Path)
    a = parser.parse_args()
    a.only = [k for k in BY_ID if k.startswith("T")]
    candidates = {
        "Pro_Right",
        "Pro_Left",
        "full_ry-h2-w0611",
        "full_ry-h2-w0611-ring",
        "full_ry-h2-a1-ring",
        "full_ry-h6-ring",
    }
    cases = read(ROOT.parent / "adapters/catalog/registrations.json")
    with ProcessPoolExecutor(3) as pool:
        pending = [
            pool.submit(adjacent, c, a.parts) for c in cases if c["id"] in candidates
        ]
        native = [pool.submit(trial, job) for job in jobs(a)]
        rows = []
        for job in native + pending:
            r = job.result()
            if r is not None:
                rows.append(r)
                print(r["plate"], r["reference"], r["sequence"], flush=True)
    cap = next(
        x
        for x in read(ROOT.parent / "adapters/catalog/mesh_registrations.json")
        if x["id"] == "gripper_base"
    )
    gripper = move(registered(a.parts, dict(cap, lowest_part=False)), -16.5)
    r = inspect("T31", "PiPER / complete gripper base", gripper)
    near = move(gripper, -0.005)
    seat = mesh_hit(bmesh(load("T31")), near)
    fast = max(mesh_hit(bmesh(q), near) for q in hardware().values())
    assert max(seat, fast) < EPS, (seat, fast)
    r.update(extra_plate_hit_mm3=round(seat, 7), extra_screw_hit_mm3=round(fast, 7))
    rows.append(r)
    with (ROOT / "access.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[-1]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "installation-order checks")


if __name__ == "__main__":
    main()
