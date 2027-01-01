"""Power path solids and service bores. Lead screws use CAD major envelopes, no swept thread cut.
Configuration at zero: gate shut, eccentric centered at its reference angle (offset in dock.py).
"""

from .kernel import *


def gate_slide():
    # Internally threaded nonrotating extension. Thread lead +0.70, screw moves the gate.
    g = zone(50, -30.3, 12, 6, -8.75, 4.65, 0.48)
    g = clean(fuse(g, box(44, -31, -0.85, 12, 22, 5.50)))
    g = clean(fuse(g, box(46, -32.95, 3.5, 8, 5.3, 30.95)))
    return cut(g, cyl(2.02, 5.7, 35, 50, -30.30))


def gate_bracket():
    f = zone(55.9, -30.30, 30.4, 18.5, 32, 35, 1.2)
    for x in (43.4, 60.1):
        for y in (-36.95, -23.65):
            f = cut(f, cyl(1.38, 31, 36, x, y))
    f = fuse(f, zone(50, -30.3, 14.4, 16.0, 34.8, 55.35, 1.6))
    f = cut(f, box(45.64, -33.21, 31.6, 8.72, 5.82, 20.48))
    f = cut(f, cyl(4.60, 52.07, 56, 50, -30.3))
    # motor locating socket and two pilots
    f = cut(f, cyl(3.15, 31, 36, 64, -30.3))
    for dx, dy in [(4, 0), (-4, 0)]:
        f = cut(f, cyl(0.87, 31, 36, 64 + dx, -30.3 + dy))
    return clean(f)


def gear(x, clock, bore):
    # 28T x m0.5, circular-pitch envelope, modest backlash. Use standard generated involutes for procurement.
    pts = []
    for k in range(28):
        for ang, r in [
            (-4.33, 6.37),
            (-3.01, 7.0),
            (-1.23, 7.5),
            (1.23, 7.5),
            (3.01, 7.0),
            (4.33, 6.37),
        ]:
            pts.append(xy(r, clock + ang + k * 360 / 28))
    s = prism(pts, 55.72, 59.85)
    # D hub. Match arbor flat on the same side regardless of the tooth phase.
    s = cut(s, common(cyl(bore, 55, 61), box(-3, -3, 54, bore + 2.7, 6, 8)))
    return offset(s, x, -30.3)


def dshaft(r, z1, z2):
    return common(cyl(r, z1, z2), box(-3, -3, z1 - 1, r + 2.68, 6, z2 - z1 + 2))


def drive_solids():
    p = []

    def ad(n, s, g, c="silver", m="steel", label=""):
        p.append(model_item(n, check(s, n), g, c, m, 1, label))

    for letter in ["R", "L"]:

        def sx(q):
            if letter == "R":
                return q
            from OCP.gp import gp_Ax2

            t = gp_Trsf()
            t.SetMirror(gp_Ax2(P(0, 0, 0), gp_Dir(1, 0, 0)))
            return BRepBuilderAPI_Transform(q, t, True).Shape()

        # gate actuator: spindle is captive at the upper end, D-flat wheel and thrust shoulder
        screw = cyl(1.985, 24.05, 55.55)
        screw = fuse(screw, cyl(2.37, 52.12, 55.48))
        screw = fuse(screw, dshaft(1.975, 55.51, 60.32))
        ad(
            "D13_GateSpindle" + letter,
            sx(offset(screw, 50, -30.3)),
            "stem" + letter,
            "silver",
            "17-4",
            "M4x0.7 lead screw",
        )
        seat = cut(cyl(4.58, 52.12, 55.34), cyl(2.40, 52.02, 55.60))
        ad(
            "D14_Thrust" + letter,
            sx(offset(seat, 50, -30.3)),
            "fixed",
            "amber",
            "Cu",
            "Axial bearing envelope",
        )
        ad(
            "D15_Driven" + letter,
            sx(gear(50, 0, 2.015)),
            "stem" + letter,
            "amber",
            "steel",
            "Driven gear m0.5 28T",
        )
        ad(
            "D16_Driver" + letter,
            sx(gear(64, 180 / 28, 1.035)),
            "motor" + letter,
            "steel",
            "steel",
            "Driver m0.5 28T",
        )
        unit = fuse(cyl(5.50, 35.0, 54.5, 64, -30.3), cyl(3.08, 33.65, 35.2, 64, -30.3))
        unit = cut(unit, cyl(1.04, 51, 55.0, 64, -30.3))
        for x in (60.0, 68.0):
            unit = cut(unit, cyl(0.62, 34.8, 37.7, x, -30.3))
        ad(
            "D17_GateMotor" + letter,
            sx(unit),
            "fixed",
            "graph",
            "envelope",
            "Braked actuator envelope",
        )
        ad(
            "D18_DriveShaft" + letter,
            sx(offset(dshaft(0.99, 51.3, 60.25), 64, -30.3)),
            "motor" + letter,
            "silver",
            "steel",
            "Motor shaft",
        )
    # 2.25 mm eccentric: angle zero corresponds to +1.825 mm hook position, y=-2.25
    u = fuse(cyl(3.43, 6.34, 7.35, 63.1, 0), cyl(0.87, 3.50, 6.52, 63.1, -2.25))
    u = fuse(u, cyl(1.16, 7, 9.5, 63.1, 0))
    ad("D19_Eccentric", u, "ecc", "amber", "17-4", "Release eccentric and drive pin")
    # Stepped screw and bearing cartridges. One floating end and motor-end locating bearing.
    for k in [-1, 1]:
        b = cut(xcyl(6.49, -2.5, 2.5), xcyl(3.0, -3, 3))
        ad(
            "D20_Axial" + ("R" if k == 1 else "L"),
            offset(b, 32.9 * k, 100, 1.15),
            "fixed",
            "steel",
            "steel",
            "6x13x5 bearing, add axial retainer",
        )
    return p


def rear_screw():
    s = xcyl(3.985, -28.94, 28.94, 100, 1.15)
    s = fuse(s, xcyl(2.988, -36.6, 37.98, 100, 1.15))
    s = fuse(s, xcyl(3.43, 28.8, 30.39, 100, 1.15))
    s = fuse(s, xcyl(3.43, -30.39, -28.8, 100, 1.15))
    x = xcyl(2.99, 37.78, 44, 100, 1.15)
    x = cut(x, box(38, 102.38, -3, 7, 2, 9))
    return fuse(s, x)


def nutroller():
    # Thread envelope is tied to screw by the helical lead law in simulate.py
    n = xcyl(5.35, -8.48, 8.48, 100, 1.15)
    n = cut(n, xcyl(4.0, -9, 9, 100, 1.15))
    return n


def release_follower():
    # open-entry blade behind latch stem, crosshead with Y slot for eccentric pin
    s = box(41.45, -4.5, 3.45, 3, 10.7, 2.6)
    s = fuse(s, box(42, 4.5, 3.45, 10.6, 2.7, 2.6))
    s = fuse(s, box(50.2, 0.0, 3.45, 2.4, 6, 2.6))
    s = fuse(s, box(51, 0.0, 3.45, 9.95, 1.6, 2.6))
    s = fuse(s, box(59.05, -3.65, 3.45, 4.25, 5.25, 2.6))
    return clean(cut(s, box(60.365, -3.32, 3.0, 1.82, 3.73, 4)))


def release_case():
    # captive shoe drive. Two screws on the inside edge, two on the outside.
    s = box(56.8, -7.0, 3.0, 13.2, 14.0, 16.5)
    s = cut(s, box(56.0, -3.80, 3.28, 11.5, 5.58, 2.94))
    s = cut(s, cyl(3.72, 5.97, 7.55, 63.1, 0))
    s = cut(s, cyl(1.26, 7.5, 9.85, 63.1, 0))
    # pin slot must span the entire cam sweep
    s = cut(s, box(59.84, -3.45, 3.28, 6.55, 3.84, 3.29))
    for x in (60.0, 67.2):
        for y in (-5, 5):
            s = cut(s, cyl(1.4, 2, 21, x, y))
            s = cut(s, cyl(2.36, 16.9, 21, x, y))
    return clean(s)
