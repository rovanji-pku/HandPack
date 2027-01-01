"""S68 printable plates. Build each from the joint toward the device, then reflect tools."""

import math, json
from pathlib import Path
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Trsf, gp_Ax2, gp_Dir
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from handpack.ring_support import reinforce, bare_socket, guide_palm
from handpack.kernel import (
    P,
    offset,
    rot,
    cut,
    common,
    fuse,
    cyl,
    xcyl,
    box,
    rev,
    poly,
    xy,
    clean,
    check,
    turn,
)

ROOT = Path(__file__).parent
PROFILES = json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))
EARS = [(-34, 34), (34, 34), (-34, -34), (34, -34)]
# Nominal nut width across flats and thickness, mm.
NUT = {2: (4, 1.6), 2.5: (5, 2), 3: (5.5, 2.4), 4: (7, 3.2), 6: (10, 5)}
HEAD = {2: 4.25, 2.5: 5.1, 3: 6.5, 4: 8, 6: 11.4, 8: 14.8}


def height(p):
    return p.get("height", 11 if p["side"] == "arm" else 10)


def positions(p):
    d, n, a = p["pattern"]
    if p["mode"] == "gauge":
        return []
    if "drive" in p:
        return [xy(d / 2, theta) for theta in p["drive"]["angles"]]
    if "coords" in p:
        return p["coords"]
    return [xy(d / 2, a + i * 360 / n) for i in range(n)]


def mirror_z(s):
    tr = gp_Trsf()
    tr.SetMirror(gp_Ax2(P(0, 0, 0), gp_Dir(0, 0, 1)))
    return BRepBuilderAPI_Transform(s, tr, True).Shape()


def outline(v, z, inset):
    """Four tangent concave arcs and four circular lugs. Keep arc centers fixed through bevels."""
    wire = BRepBuilderAPI_MakeWire()
    if v > 40:
        u = 29
        radius = v - u - inset
        p, q = u, v - inset
    else:
        u = 34
        radius = 9.6 - inset
        R = (34**2 + (v - 34) ** 2 - 9.6**2) / (2 * (9.6 - v + 34))
        p = 34 * (R + inset) / (R + 9.6)
        q = 34 + (v + R - 34) * radius / (R + 9.6)
    h = u + radius / math.sqrt(2)
    for i in range(4):

        def point(x, y):
            for _ in range(i):
                x, y = y, -x
            return P(x, y, z)

        def arc(a, b, c):
            return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(a, b, c).Value()).Edge()

        a, b = point(-p, q), point(p, q)
        wire.Add(
            BRepBuilderAPI_MakeEdge(a, b).Edge()
            if v > 40
            else arc(a, point(0, v - inset), b)
        )
        wire.Add(arc(b, point(h, h), point(q, p)))
    return wire.Wire()


def blank(v, t):
    loft = BRepOffsetAPI_ThruSections(True, True)
    loft.CheckCompatibility(False)
    for z, k in [(0, 0.65), (0.65, 0), (t - 1.45, 0), (t, 1.45)]:
        loft.AddWire(outline(v, z, k))
    loft.Build()
    return check(loft.Shape())


def hexagon(af, z0, z1):
    return poly(af / math.sqrt(3), z0, z1)


def nut_gap(p):
    return p.get("nut_setback", 0.6)


def register(s, p, t):
    """Fit the native ring with independent inside and outside running clearances.

    The stock screws seat the device on the flat datum. Lips only constrain lateral travel.
    The central hole remains open through the full height of an integral pilot.
    """
    seat = p.get("register", {})
    gap = seat.get("radial", 0.35)
    end = t
    if "inside" in seat:
        inner, reach = seat["inside"]
        r = inner / 2 - gap
        assert r - p["bore"] / 2 >= 1.5
        end = t + reach
        s = fuse(
            s,
            rev(
                [(1, t - 0.25), (r, t - 0.25), (r, end - 0.4), (r - 0.4, end), (1, end)]
            ),
        )
    if "outside" in seat:
        od, h, wall = seat["outside"]
        r = od / 2 + gap
        sections = seat.get("arcs", [[0, 360]])
        profile = [
            (r, t - 0.25),
            (r + wall, t - 0.25),
            (r + wall, t + h - 0.55),
            (r + wall - 0.55, t + h),
            (r + 0.4, t + h),
            (r, t + h - 0.4),
        ]
        for start, span in sections:
            s = fuse(s, rot(rev(profile, span), start))
    if "track" in seat:
        r1, r2, h, a, span = seat["track"]
        s = fuse(
            s,
            rot(
                rev(
                    [
                        (r1, t - 0.2),
                        (r2, t - 0.2),
                        (r2, t + h - 0.4),
                        (r2 - 0.4, t + h),
                        (r1 + 0.4, t + h),
                        (r1, t + h - 0.4),
                    ],
                    span,
                ),
                a,
            ),
        )
    return s, end


def common_features(s, arm, t):
    for x, y in EARS:
        if y > 0:
            if arm:
                boss = rev([(1, -1.55), (4.45, -1.55), (5, -1), (5, 0.2), (1, 0.2)])
                s = fuse(s, offset(boss, x, y))
            elif x < 0:
                s = cut(s, cyl(5.325, -1, 2, x, y))
            else:
                pocket = box(x - 0.4, y - 5.325, -1, 0.8, 10.65, 3)
                for dx in [-0.4, 0.4]:
                    pocket = fuse(pocket, cyl(5.325, -1, 2, x + dx, y))
                s = cut(s, clean(pocket))
        s = cut(s, cyl(2.3, -3, t + 2, x, y))
        if arm:
            s = cut(s, offset(hexagon(7.4, 5, t + 1), x, y))
        else:
            s = cut(
                s,
                offset(
                    rev([(1, t - 0.5), (2.3, t - 0.5), (3.8, t + 1), (1, t + 1)]), x, y
                ),
            )
    # Witness flute on the +Y edge of the right ear.
    if t < 14:
        s = cut(s, cyl(1.8, -2, t + 2, 34, 44.25))
    return s


def radial(s, p, t):
    end = t + p["sleeve"]
    ring = rev(
        [
            (19.3, t - 0.5),
            (25, t - 0.5),
            (25, end + 0.7),
            (24.4, end + 1.3),
            (20.75, end + 1.3),
            (20.35, end + 0.9),
            (20.35, end),
            (19.3, end),
        ]
    )
    s = fuse(s, ring)
    for a in (45, 135, 225, 315):
        z = end - 4.1
        s = cut(s, rot(xcyl(1.75, 17, 28, 0, z), a))
        s = cut(s, rot(xcyl(3.4, 24.6, 28, 0, z), a))
    # A shallow plenum under the terminal block preserves the M3 bosses.
    s = cut(s, cyl(18.1, t - 5, t + 0.3))
    return cut(s, box(-7.5, 0, t - 5, 15, 60, 25))


def cross_drive(s, p, t):
    """Radial access. A straight-loading metal nut is retained by its flats."""
    d = p["drive"]
    m = p["m"]
    z = t + d["z"]
    if "flat" in d:
        s = cut(s, box(-30, d["flat"], t, 60, 30, 20))
    if "window" in d:
        w = d["window"]
        s = cut(s, box(-w / 2, 0, t, w, 32, 20))
        w = d["outer_window"]
        mask = cut(box(-w / 2, 0, t, w, 32, 20), cyl(15.1, t - 0.1, t + 21))
        s = cut(s, mask)
    for angle in d["angles"]:
        s = cut(s, rot(xcyl((m + 0.5) / 2, d.get("begin", 1), 32, 0, z), angle))
        if "pocket" in d:
            r1, r2 = d["pocket"]
            af = NUT[m][0] + 0.4
            nut = offset(turn(hexagon(af, r1, r2), (0, 1, 0), 90), z=z)
            chute = box(r1, -af / 2, z - af / math.sqrt(12), r2 - r1, af, 18)
            s = cut(s, rot(clean(fuse(nut, chute)), angle))
        if "open" in d:
            r, w = d["open"]
            channel = fuse(xcyl(w / 2, r, 30, 0, z), box(r, -w / 2, z, 30 - r, w, 12))
            s = cut(s, rot(clean(channel), angle))
        if "seat" in d:
            r, w = d["seat"]
            relief = xcyl(w / 2, r, 60 if "post" in p else 32, 0, z)
            if p["id"] in ("T22", "T31"):
                # The M3 head clears the plate by 0.25 mm. Clip the lower
                # chord of the oversize entry at the shoulder to avoid
                # cutting a radial line right across the flat front face.
                assert z - 2.75 >= t + 0.24
                relief = common(relief, box(0, -5, t, 61, 10, 10))
            s = cut(s, rot(relief, angle))
    return clean(s) if p["id"] in ("T22", "T31") else s


def native(s, p, t):
    m = p["m"]
    s, end = register(s, p, t)
    if "nest" in p:
        # Guide the long flats of a rectangular carrier. Leave both ends open.
        for side in (-1, 1):
            for x in (-21, 21):
                rib = box(x - 5, 22.4 if side > 0 else -25.4, t - 0.2, 10, 3, 2.4)
                s = fuse(s, rib)
    if "spigot" in p:
        d, h = p["spigot"]
        end += h
        s = fuse(
            s,
            rev(
                [
                    (2, t - 0.5),
                    (d / 2, t - 0.5),
                    (d / 2, end - 0.6),
                    (d / 2 - 0.6, end),
                    (2, end),
                ]
            ),
        )
    if "stop" in p:
        r, a, d, h = p["stop"]
        s = fuse(
            s,
            offset(
                rev(
                    [
                        (0, t - 0.2),
                        (d / 2, t - 0.2),
                        (d / 2, t + h - 0.4),
                        (d / 2 - 0.4, t + h),
                        (0, t + h),
                    ]
                ),
                *xy(r, a)
            ),
        )
    r = p["bore"] / 2
    s = cut(
        s,
        rev(
            [
                (0, -1),
                (r + 1.55, -1),
                (r, 0.55),
                (r, end - 0.55),
                (r + 1.55, end + 1),
                (0, end + 1),
            ]
        ),
    )
    if "post" in p:
        if "flat" in p:
            # The PiPER gripper seats at the lip of this D-shaped socket.
            tip = t + p["sleeve"]
            cup = rev(
                [
                    (0, t - 0.30),
                    (28.6, t - 0.30),
                    (28.6, tip - 0.46),
                    (28.14, tip),
                    (0, tip),
                ]
            )
            void = cyl(20.35, t - 0.4, tip + 0.2)
            void = cut(void, box(-28, -26, t - 1, 28 - p["flat"], 52, 10))
            s = fuse(s, cut(cup, void))
        else:
            s = cut(s, box(-34, -11, t - 0.04, 23.8, 22, 8.4))
        s = bare_socket(s, p["post"], p["bore"], t, mirror_z)
    if "liners" in p:
        s = reinforce(s, p["liners"], end, 0, mirror_z)
    if p["mode"] == "radial":
        return radial(s, p, t)
    if "drive" in p:
        s = cross_drive(s, p, t)
    for x, y in [] if "drive" in p else positions(p):
        s = cut(s, cyl((m + 0.5) / 2, -1, end + 1, x, y))
        if p["mode"] == "nut":
            af, h = NUT[m]
            seat = hexagon(af + 0.4, -1, h + nut_gap(p))
            if p.get("nut_clock"):
                seat = rot(seat, p["nut_clock"])
            s = cut(s, offset(seat, x, y))
        else:
            s = cut(s, cyl(p.get("head", HEAD[m]) / 2, -1, m + 0.5, x, y))
        if "bosses" in p:
            d, h = p["bosses"]
            s = cut(s, cyl(d / 2, t - h, t + 1, x, y))
    for x, y, d, h in p.get("pins", []):
        face = t + p.get("spigot", [0, 0])[1]
        s = cut(s, cyl((d + 0.5) / 2, face - h, face + 1, x, y))
    if "boss" in p:
        d, h = p["boss"]
        s = cut(s, cyl(d / 2, end - h, end + 1))
    if "cage" in p:
        s = guide_palm(s, p["cage"], end, mirror_z)
    if "slot" in p:
        a, w, h = p["slot"]
        s = cut(s, rot(box(0, -w / 2, t - h, 60, w, h + 1), a))
    if "window" in p:
        width, length, cy, depth = p["window"]
        s = cut(
            s, box(-width / 2, cy - length / 2, end - depth, width, length, depth + 1)
        )
    return s


def plate(p):
    arm = p["side"] == "arm"
    t = height(p)
    s = common_features(blank(p["waist"], t), arm, t)
    s = native(s, p, t)
    return check(s if arm else mirror_z(s), p["id"])


def hardware():
    """Nominal envelopes. A smooth major cylinder represents each thread."""
    screw = rev(
        [
            (0, -14.8),
            (3.1, -14.8),
            (3.5, -14.4),
            (3.5, -10.8),
            (2, -10.8),
            (2, 8.8),
            (1.6, 9.2),
            (0, 9.2),
        ]
    )
    screw = cut(screw, hexagon(3, -15, -12.65))
    washer = cut(cyl(4.5, -10.8, -10), cyl(2.15, -11, -9))
    nut = cut(hexagon(7, 5, 8.2), cyl(2, 4, 9))
    return {"bolt": screw, "washer": washer, "nut": nut}
