"""R66. The old planar native definitions are reused, but the coupling is new.
+Z toward the arm, XY face at Z=0. Cross-bolts enter from the OD, toward +Z.
"""

from pathlib import Path
from functools import lru_cache
import json, math, copy
from handpack.kernel import (
    P,
    rev,
    rot,
    turn,
    cut,
    fuse,
    offset,
    clean,
    check,
    box,
    cyl,
    xcyl,
    zone,
    poly,
    xy,
    compound,
    common,
)
from manual import parts as native

ROOT = Path(__file__).parent
ANGLES = (30, 150, 210, 330)
SLOPE = 10.0
NUT_R = 24.7
Z_AXIS = -3.98
GRIP = 5.48
LENGTH = 8.0
AXIS_CLEAR = 1.74
RADIAL_GAP = 0.2
SIDE_GAP = 0.20
END_GAP = 0.25
R0, R1 = 21.85, 27.55
HALF = 4.1
LONG = 8.44
REGULAR = 7.63
NUT_AF = 5.5
NUT_T = 1.8
FEED = 3.75
SQUARE = 5.86
PAD_T = 2.04
HEAD = 2.85
HEAD_H = 1.65
CLOCK = {
    "A02": -30,
    "A05": -45,
    "A06": -45,
    "A08": -40.5,
    "T03": -40.4,
    "T07": -45,
    "T08": -45,
    "T09": -45,
    "T15": 45,
    "T17": -45,
    "T18": -45,
}
OD = {"A07": 102, "A08": 79, "A09": 71, "T03": 72, "T07": 68, "T09": 78}


def spec(p):
    q = copy.deepcopy(p)
    k = p["id"]
    q["diameter"] = OD.get(k, 66.0)
    q["clock"] = CLOCK.get(k, 0.0)
    q["height"] = native.height(p)
    q["nut_clock"] = 30.0 - q["clock"]
    return q


BY_ID = {p["id"]: spec(p) for p in native.PROFILES}
PROFILES = list(BY_ID.values())


def place(s, angle):
    return rot(offset(turn(s, (0, 1, 0), SLOPE), NUT_R, 0, Z_AXIS), angle)


def stem(p):
    return "R66_" + p["file"]


def shape_plate(p):
    # Continuous perimeter. Roll both edges into the annular shoulder.
    t = p["height"]
    R = p["diameter"] / 2
    bend = min(1.30, R - 31.8)
    a = rev(
        [
            (0, 0),
            (R - 0.50, 0),
            (R - 0.17, 0.23),
            (R, 0.62),
            (R, t - bend),
            (R - 0.10, t - bend * 0.56),
            (R - 0.38, t - bend * 0.23),
            (R - bend, t),
            (0, t),
        ]
    )
    # Clip the rectangular gripper guide rails to the same cylindrical envelope.
    if p["id"] == "T19":
        a = native.native(a, {k: v for k, v in p.items() if k != "nest"}, t)
        mask = cyl(R - 1.35, t - 0.3, t + 2.2)
        for sign in (-1, 1):
            for x in [-16, 16]:
                rib = zone(x, sign * 23.9, 12.0, 3.0, t - 0.24, t + 2.1, 0.48)
                a = fuse(a, common(rib, mask))
    else:
        a = native.native(a, p, t)
    if p["side"] == "tool":
        a = native.mirror_z(a)
    return rot(a, p["clock"])


def key_blank(i):
    # Each tool socket is the negative of the matching key with explicit
    # independent axial, side and end clearances. One tongue is deeper.
    high = LONG if i == 0 else REGULAR
    s = zone((R1 + R0) / 2, 0, R1 - R0, 2 * HALF, -high, 0.3, 0.63)
    # Two ramps on the free tip ease initial alignment without tapering the bearing faces.
    for sign in (-1, 1):
        q = box(-6, HALF, -6, 12, 12, 12)
        q = turn(q, (1, 0, 0), -45, (0, HALF, 0))
        q = offset(q, (R1 + R0) / 2, -0.45, -high)
        if sign < 0:
            q = turn(q, (0, 0, 1), 180, ((R1 + R0) / 2, 0, 0))
        s = cut(s, q)
    return s


def pocket(i):
    h = (LONG if i == 0 else REGULAR) + END_GAP
    return zone(
        (R1 + R0) / 2, 0, R1 - R0 + 2 * RADIAL_GAP, 2 * (HALF + SIDE_GAP), -h, 0.4, 0.58
    )


def on_joint(a, arm):
    for i, t in enumerate(ANGLES):
        if arm:
            a = fuse(a, rot(key_blank(i), t))
            # Load a DIN 562 square nut radially into a blind seat before joining.
            a = cut(
                a, place(box(-5.8, -SQUARE / 2, -SQUARE / 2, 5.8, SQUARE, SQUARE), t)
            )
            a = cut(a, place(xcyl(AXIS_CLEAR, -4.1, 4.1), t))
        else:
            a = cut(a, rot(pocket(i), t))
            a = cut(a, place(xcyl(AXIS_CLEAR, 1.8, 14), t))
            a = cut(a, place(xcyl(3.15, GRIP, 34), t))
    return clean(a)


def plate(p):
    a = shape_plate(p)
    return check(on_joint(a, p["side"] == "arm"), "R66 " + p["id"])


def button():
    # ISO 7380-1 M3 x 8. The thread is represented by a smooth major cylinder.
    s = rev(
        [
            (0, -8),
            (1.2, -8),
            (1.495, -7.7),
            (1.495, 0),
            (HEAD, 0),
            (HEAD, 0.32),
            (2.70, 0.65),
            (2.35, 1.08),
            (1.92, 1.43),
            (1.50, HEAD_H),
            (0, HEAD_H),
        ]
    )
    s = cut(s, poly(2.0 / math.sqrt(3), 0.59, 2.0))
    return offset(turn(s, (0, 1, 0), 90), x=GRIP)


def nut():
    t = NUT_T
    u = NUT_AF
    return cut(box(-t, -u / 2, -u / 2, t, u, u), xcyl(1.50, -t - 0.1, 0.1))


def nut_entry(theta):
    """Swept boxes for a free-side lift followed by a short slide into the key."""
    a = math.radians(SLOPE)
    c, s = math.cos(a), math.sin(a)
    b = NUT_AF / 2
    x0 = NUT_R - (FEED + NUT_T) * c - b * s
    x1 = NUT_R - FEED * c + b * s
    z1 = Z_AXIS + (FEED + NUT_T) * s + b * c
    assert x1 < R0 - 0.25 and z1 < -0.25
    lift = rot(box(x0, -b, -18, x1 - x0, NUT_AF, 18 + z1), theta)
    slide = place(box(-FEED - NUT_T, -b, -b, FEED + NUT_T, NUT_AF, NUT_AF), theta)
    return lift, slide


@lru_cache(None)
def hardware():
    s = check(button())
    n = check(nut())
    return {
        label + str(i + 1): place(piece, t)
        for i, t in enumerate(ANGLES)
        for label, piece in [("M3x8_", s), ("Square_", n)]
    }
