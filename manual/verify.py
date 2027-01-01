"""Geometric acceptance tests on the distributed files. Run without -O."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import csv
import trimesh
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from handpack.kernel import cyl, xcyl, rot, offset, readstep, check, solids, turn
from .parts import (
    PROFILES,
    ROOT,
    EARS,
    hardware,
    height,
    positions,
    mirror_z,
    NUT,
    hexagon,
    nut_gap,
)
from .build import CAD, PRINT, volume, file_stem, EXAMPLE, BY_ID

EPS = 1e-4


@lru_cache(None)
def load(k):
    return check(readstep(CAD / (file_stem(k) + ".step")), k)


def overlap(a, b):
    op = BRepAlgoAPI_Common(a, b)
    assert op.IsDone() and not op.Shape().IsNull()
    return abs(volume(op.Shape()))


def test_part(p):
    k = p["id"]
    s = load(k)
    m = trimesh.load(PRINT / (file_stem(k) + ".stl"), force="mesh")
    assert (
        m.is_volume and m.body_count == 1 and abs(m.volume / volume(s) - 1) < 0.002
    ), k
    parts = [
        offset(item, x, y)
        for item in hardware().values()
        for x, y in EARS
        if (not k.startswith("fit") or y > 0)
    ]
    for item in parts:
        assert overlap(s, item) < EPS, k
    for x, y in EARS:
        if k.startswith("fit") and y < 0:
            continue
        if p.get("side") == "arm" or k == "fit-arm":
            # Nut bearing annulus at +5 and accessible nut insertion path.
            assert overlap(s, cyl(3.45, 4.8, 5, x, y)) > 3.8, k
            assert overlap(s, offset(hexagon(7, 5, 16), x, y)) < EPS, k
        else:
            # Washer bearing annulus and a straight approach for the driver.
            assert overlap(s, cyl(4.5, -10, -9.8, x, y)) > 7, k
            assert overlap(s, cyl(4.5, -34, -10, x, y)) < EPS, k
    if k.startswith("fit"):
        return k
    t = height(p)
    if p["side"] == "tool":
        s = mirror_z(s)
    # Probe the shaft, head/nut seats and the material directly under them.
    d = p["m"]
    if "drive" in p:
        spec = p["drive"]
        z = t + spec["z"]
        for a in spec["angles"]:
            shaft = xcyl(d / 2, spec.get("begin", 1), 32, 0, z)
            assert overlap(s, rot(shaft, a)) < EPS, k
            if "pocket" in spec:
                af, h = NUT[d]
                r = spec["pocket"][1]
                nut = turn(hexagon(af, r - h, r), (0, 1, 0), 90)
                for shift in [0, 1, 3, 6]:
                    assert overlap(s, rot(offset(nut, z=z + shift), a)) < EPS, k
                assert overlap(s, rot(offset(nut, x=0.2, z=z), a)) > 0.5, k
            if "seat" in spec:
                seat = spec["seat"][0]
                head_radius = {2.5: 2.25, 3: 2.75, 4: 3.5}[d]
                assert overlap(s, rot(xcyl(head_radius, seat, 35, 0, z), a)) < EPS, k
                assert (
                    overlap(s, rot(xcyl(head_radius, seat - 0.2, seat, 0, z), a)) > 1
                ), k
    elif p["mode"] == "radial":
        z = t + p["sleeve"] - 4.1
        for angle in [45, 135, 225, 315]:
            assert overlap(s, rot(xcyl(1.5, 16.6, 24.6, 0, z), angle)) < EPS
            assert overlap(s, rot(xcyl(2.75, 24.6, 28, 0, z), angle)) < EPS
            assert overlap(s, rot(xcyl(2.75, 24.35, 24.6, 0, z), angle)) > 2
    else:
        for x, y in positions(p):
            assert overlap(s, cyl(d / 2, -1, t + 8, x, y)) < EPS, k
            if p["mode"] == "socket":
                r = {2: 1.9, 2.5: 2.25, 3: 2.75, 4: 3.5, 6: 5, 8: 6.5}[d]
                seat = d + 0.5
                head = cyl(r, 0.5, seat, x, y)
            else:
                af, h = NUT[d]
                seat = h + nut_gap(p)
                head = offset(hexagon(af, nut_gap(p), seat), x, y)
            assert overlap(s, head) < EPS, k
            assert overlap(s, offset(head, z=0.25)) > 0.5, k
    for x, y, diam, depth in p.get("pins", []):
        face = t + p.get("spigot", [0, 0])[1]
        assert overlap(s, cyl(diam / 2, face - depth, face + 1, x, y)) < EPS, k
        assert (
            overlap(s, cyl(diam / 2, face - depth - 0.2, face - depth, x, y)) > 0.4
        ), k
    assert overlap(s, cyl(p["bore"] / 2 - 0.02, -1, t + 16)) < EPS, k
    return k


def test_pair(pair):
    a, b = map(load, pair)
    v = overlap(a, b)
    assert v < EPS, (pair, v)
    return [*pair, round(v, 7)]


def main():
    assert __debug__, "Assertions required"
    arms, tools = (
        [p["id"] for p in PROFILES if p["side"] == side] for side in ("arm", "tool")
    )
    pairs = [(a, t) for a in arms for t in tools]
    assert len(set(arms + tools)) == len(PROFILES)
    assert solids(readstep(EXAMPLE)) == 14
    with ProcessPoolExecutor(5) as pool:
        checked = list(
            pool.map(test_part, PROFILES + [{"id": "fit-arm"}, {"id": "fit-tool"}])
        )
        print("Checked parts", len(checked), flush=True)
        rows = list(pool.map(test_pair, pairs))
    assert overlap(load("fit-arm"), load("fit-tool")) < EPS
    wrong = {
        angle: round(overlap(load("A01"), rot(load("T02"), angle)), 3)
        for angle in [90, 180, 270]
    }
    assert min(wrong.values()) > 50
    print("A01/T02 wrong rotations, overlap in mm^3", wrong)
    with (ROOT / "pairs.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["arm", "tool", "nominal_plate_overlap_mm3", "arm_models", "tool_models"]
        )
        for a, t, v in rows:
            w.writerow(
                [
                    a,
                    t,
                    v,
                    " / ".join(BY_ID[a]["models"]),
                    " / ".join(BY_ID[t]["models"]),
                ]
            )
    print(len(rows), "plate pairs passed")


if __name__ == "__main__":
    main()
