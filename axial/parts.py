"""Axial E66 geometry, in mm. The +Z side is the arm. The flanges meet at Z=0."""

from pathlib import Path
import copy, math
from functools import lru_cache
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GC import GC_MakeArcOfCircle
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
R = 32.5
EAR = 4.65
ROOT_FILLET = 2.70
ANGLES = (345, 75, 165, 255)
HEIGHT_ARM = 11.0
HEIGHT_TOOL = 10.0
HEAD_PLANE = -6.65
NUT_PLANE = 6.25
LENGTH = 16.0
PITCH = 0.50
NUT_AF = 5.5
NUT_T = 2.4
NUT_POCKET = 5.85
HEAD_R = 2.75
HEAD_H = 3.0
ENTRY = 3.1
BORE = 1.75
LOCATOR = 3.0
GAP = 0.18
RELIEF = 0.2
LONG = 2.45
SHORT = 1.50
END_GAP = 0.25
# The through-bolt stays fixed. Only the native adapter features rotate.
CLOCK = {
    "A08": 7.5,
    "T05": 15.0,
    "T06": 15.0,
    "T07": -15.0,
    "T10": 27.0,
    "T12": 30.0,
    "T13": 30.0,
    "T19": 12.0,
    "T24": 30.0,
    "T25": 30.0,
    "T30": -15.0,
}
OD = {"A07": 102, "A08": 79, "A09": 71, "T03": 72, "T07": 68, "T09": 78}


def spec(src):
    p = copy.deepcopy(src)
    k = p["id"]
    p.update(
        height=native.height(p),
        diameter=OD.get(k, 66),
        clock=CLOCK.get(k, 0.0),
        nut_clock=0.0,
    )
    return p


BY_ID = {p["id"]: spec(p) for p in native.PROFILES}
PROFILES = list(BY_ID.values())


def stem(p):
    return "E66_" + p["file"]


def site(s, deg):
    return rot(offset(s, x=R), deg)


def outline(rad, z, inset):
    # All arc centres stay fixed during the bevel. The two concave arcs
    # are tangent to both the base and the round tip of each small ear.
    f = ROOT_FILLET
    c = ((rad + f) ** 2 + R**2 - (EAR + f) ** 2) / (2 * R)
    d = math.sqrt((rad + f) ** 2 - c * c)
    a = math.degrees(math.atan2(d, c))
    b = math.degrees(math.atan2(d, c - R))
    wire = BRepBuilderAPI_MakeWire()

    def arc(theta, x, y, r, start, end):
        def point(q):
            dx, dy = xy(r, q)
            co, si = xy(1, theta)
            return P(co * (x + dx) - si * (y + dy), si * (x + dx) + co * (y + dy), z)

        edge = GC_MakeArcOfCircle(
            point(start), point((start + end) / 2), point(end)
        ).Value()
        wire.Add(BRepBuilderAPI_MakeEdge(edge).Edge())

    for theta in ANGLES:
        arc(theta, c, -d, f + inset, 180 - a, 180 - b)
        arc(theta, R, 0, EAR - inset, -b, b)
        arc(theta, c, d, f + inset, b - 180, a - 180)
        arc(theta, 0, 0, rad - inset, a, 90 - a)
    assert wire.IsDone()
    return wire.Wire()


def blank(p):
    t = p["height"]
    r = p["diameter"] / 2
    if r >= R + EAR:
        return rev(
            [(0, 0), (r - 0.30, 0), (r, 0.30), (r, t - 0.60), (r - 0.60, t), (0, t)]
        )
    loft = BRepOffsetAPI_ThruSections(True, True)
    loft.CheckCompatibility(False)
    for z, i in [(0, 0.30), (0.30, 0), (t - 0.60, 0), (t, 0.60)]:
        loft.AddWire(outline(r, z, i))
    loft.Build()
    return check(loft.Shape(), p["id"] + " blank")


def base(p):
    t = p["height"]
    q = rot(blank(p), -p["clock"])
    if p["id"] == "T19":
        q = native.native(q, {k: v for k, v in p.items() if k != "nest"}, t)
        mask = cyl(31.65, t - 0.3, t + 2.2)
        for side in (-1, 1):
            for x in (-16, 16):
                q = fuse(
                    q,
                    common(zone(x, side * 23.9, 12, 3, t - 0.24, t + 2.1, 0.48), mask),
                )
    else:
        q = native.native(q, p, t)
    q = rot(q, p["clock"])
    if p["side"] == "tool":
        q = native.mirror_z(q)
    return q


def pilot(i):
    depth = LONG if i == 0 else SHORT
    return rev(
        [
            (0, 0.25),
            (LOCATOR, 0.25),
            (LOCATOR, -depth + 0.38),
            (LOCATOR - 0.38, -depth),
            (0, -depth),
        ]
    )


def recess(i):
    depth = (LONG if i == 0 else SHORT) + END_GAP
    r = LOCATOR + GAP
    if not i:
        return cyl(r, -depth, 0.15)
    q = box(-RELIEF, -r, -depth, 2 * RELIEF, 2 * r, depth + 0.15)
    for u in (-RELIEF, RELIEF):
        q = fuse(q, cyl(r, -depth, 0.15, u))
    return clean(q)


def nut_blank(flats, lo, hi):
    return rot(native.hexagon(flats, lo, hi), 30)


def relief_for_cup(q, p):
    # Keep the stop and inner ring in place. Split only the raised outer
    # guard where a nut or a screw must enter from the device side.
    k = p["id"]
    if k not in ("A01", "A09", "T01", "T07"):
        return q
    arm = p["side"] == "arm"
    t = p["height"]
    for a in ANGLES:
        opening = box(27.96, -3.84, t if arm else -t - 5, 12, 7.68, 5)
        q = cut(q, rot(opening, a))
    return q


def joint(q, p):
    arm = p["side"] == "arm"
    q = relief_for_cup(q, p)
    for i, a in enumerate(ANGLES):
        if arm:
            q = fuse(q, site(pilot(i), a))
            q = cut(q, site(cyl(BORE, -LONG - 0.5, 20), a))
            q = cut(q, site(nut_blank(NUT_POCKET, NUT_PLANE, 20), a))
        else:
            q = cut(q, site(recess(i), a))
            q = cut(q, site(cyl(BORE, -25, 0.3), a))
            q = cut(q, site(cyl(ENTRY, -24, HEAD_PLANE), a))
    # A pair of small blind witness marks identifies the long locator.
    outer = max(R + EAR, p["diameter"] / 2)
    q = cut(
        q, rot(xcyl(0.72, outer - 0.42, outer + 1, 0, 3.7 if arm else -3.7), ANGLES[0])
    )
    return check(clean(q), p["id"])


def plate(p):
    return joint(base(p), p)


def screw():
    # ISO 4762 M3 x 16 nominal envelope, thread represented by a major cylinder.
    z = HEAD_PLANE
    s = rev(
        [
            (0, z - HEAD_H),
            (HEAD_R - 0.20, z - HEAD_H),
            (HEAD_R, z - HEAD_H + 0.2),
            (HEAD_R, z),
            (1.495, z),
            (1.495, z + LENGTH - 0.25),
            (1.245, z + LENGTH),
            (0, z + LENGTH),
        ]
    )
    return check(cut(s, poly(2.5 / math.sqrt(3), z - HEAD_H - 0.1, z - HEAD_H + 1.35)))


def nut():
    # ISO 4032 M3, nominal AF and height. Both thread volumes use a smooth representation.
    q = nut_blank(NUT_AF, NUT_PLANE, NUT_PLANE + NUT_T)
    d = NUT_AF / math.sqrt(3)
    limits = rev(
        [
            (0, NUT_PLANE),
            (d - 0.37, NUT_PLANE),
            (d + 0.02, NUT_PLANE + 0.22),
            (d + 0.02, NUT_PLANE + NUT_T - 0.22),
            (d - 0.37, NUT_PLANE + NUT_T),
            (0, NUT_PLANE + NUT_T),
        ]
    )
    q = common(q, limits)
    return check(cut(q, cyl(1.50, NUT_PLANE - 0.1, NUT_PLANE + NUT_T + 0.1)))


@lru_cache(None)
def hardware():
    return {
        k + str(i + 1): site(s, a)
        for i, a in enumerate(ANGLES)
        for k, s in [("M3x16_", screw()), ("Hex_", nut())]
    }
