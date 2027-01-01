"""C04 wrist set in the common HandPack coordinate system. All lengths in mm.
Physical reference hardware uses stepped shafts. Threads are not included in the B-rep.
M and H01 carry mating fastener thread extensions. Keep-out volumes remain named.
"""

from .kernel import *
from .coupler import common_parts, assemble, pads
import csv

PLATES = CAD / "adapters"
E_PL = CAD / "electromechanical"
AIDS = ["PiPER_2F", "Dex3_1_R", "Wave_W01_R"]
P_RING = 35.0
PR = [22.5 + 45 * i for i in range(8)]
P_POWER = -4.28
P_ETH = 4.43
CM = 9 + ARM_H
CH = -9 - POD_H
CABLE_Z = 14.0
SHELL = 39.0
# Candidate width/depth/height including termination clearance. Not a vendor drawing.
ISO_SIZE = (30.0, 12.0, 9.0)
HOLDER_SIZE = (32.0, 13.0, 10.0)


def keyedring(r, za, zb, lead=0.4):
    return rev(
        [
            (0, za),
            (r - lead, za),
            (r, za + lead),
            (r, zb - lead),
            (r - lead, zb),
            (0, zb),
        ]
    )


def shear_pin(i, r, a, z0, z1):
    b = keyedring(1.498, z0, z1, 0.15)
    if i:
        b = common(b, box(-1.24, -2, z0 - 0.3, 2.48, 4, z1 - z0 + 0.6))
    return rot(offset(b, r), a)


def screw(r, head, h, z, depth):
    q = fuse(cyl(r, z, z + depth), cyl(head, z, z + h))
    return cut(q, poly(head * 0.51, z - 0.2, z + h * 0.50))


def wrist_mount():
    s = keyedring(32, 9, CM, 0.42)
    s = clean(fuse(s, zone(0, -31.8, 29.6, 13.4, 9, CM, 2.25)))
    for i in range(6):
        x, y = xy(24.5, 60 * i)
        s = cut(s, cyl(2.22, 8, 20, x, y))
        s = cut(s, cyl(3.74, 8, 12.20, x, y))
    s = cut(s, cyl(2, 14.3, 20, *xy(24.5, 45)))
    for a in BOLT:
        s = cut(s, cyl(1.65, 8, 17, *xy(R_BOLT, a)))
    s = drill(s, DRIVE_R, DRIVE_ANGLES, cyl(1.508, 8.9, 13.85))
    s = cut(s, cyl(9.15, 8.86, 18.2))
    # Jackets stop before the RM counterbores. Narrow potted channel clears the seats.
    s = cut(s, box(-6.95, -26.6, 10.22, 13.9, 26.6, 10.0))
    s = cut(s, box(-15.0, -40, 14.0, 30.0, 10.5, 6))
    for x, r in [(P_POWER, 4.16), (P_ETH, 3.57)]:
        s = cut(s, ycyl(r, -41, -26.5, x, 14.0))
    for x in (-11.28, 11.28):
        s = cut(s, cyl(1.025, 9.56, 15.0, x, -34.05))
    return clean(s)


def bootcap():
    s = zone(0, -34.0, 29.45, 8.86, 14.06, 18.98, 2.0)
    for x, r in [(P_POWER, 4.16), (P_ETH, 3.57)]:
        s = cut(s, ycyl(r, -40, -25, x, 14.0))
    for x in (-11.28, 11.28):
        s = cut(s, cyl(1.4, 13, 20, x, -34.05))
        s = cut(s, cyl(2.38, 17.14, 20, x, -34.05))
    return s


def wafer():
    # 5.40 web over a 9.1 mm electronics bay. M4 sockets are tapped through the web.
    s = keyedring(SHELL, CH, -9, 0.77)
    s = cut(s, cyl(30.80, CH - 1, -14.40))
    s = cut(s, cyl(9.15, CH - 1, -8.8))
    for a in BOLT:
        s = cut(s, cyl(1.65, -14.6, -8.9, *xy(R_BOLT, a)))
    for x in (-21.4, 21.4):
        for y in (-14.6, 14.6):
            s = fuse(s, cyl(2.22, -14.90, -14.2, x, y))
            s = cut(s, cyl(0.8, -15.1, -10.60, x, y))
    s = drill(s, P_RING, PR, cyl(1.25, CH - 0.4, CH + 6.55))
    s = drill(s, DRIVE_R, DRIVE_ANGLES, cyl(1.508, -13.85, -8.9))
    s = drill(s, P_RING, POD_ANGLES, cyl(1.508, CH - 0.2, CH + 3.50))
    return clean(s)


def case_window(tag):
    s = wafer()
    if tag in ("A", "C"):
        s = cut(s, rot(box(-8.4, -44, -24, 16.8, 20.0, 7.6), -90 if tag == "A" else 0))
    if tag == "B":
        # Rear tangential service opening, retained by two lateral lands.
        s = cut(s, box(-16.65, 35.05, -22.2, 33.30, 10, 11.75))
        s = cut(s, box(-6.4, 26, -24, 12.8, 19, 7.75))
        for x in (-19.8, 19.8):
            s = cut(s, ycyl(1.025, 27.3, 40, x, -16.3))
    return clean(s)


def backplate(tag):
    hh = END_H[TOOLS.index(tag)]
    z0 = CH - hh
    s = keyedring(SHELL, z0, CH, 0.50)
    s = drill(s, P_RING, POD_ANGLES, cyl(1.508, CH - 3.40, CH + 0.2))
    for a in PR:
        x, y = xy(P_RING, a)
        s = cut(s, cyl(1.70, z0 - 1, CH + 0.1, x, y))
        s = cut(s, cyl(2.73, z0 - 1, z0 + 2.30, x, y))
    if tag == "A":
        for a in [105 + 60 * i for i in range(6)]:
            s = cut(s, cyl(1.25, z0 - 0.3, CH + 0.20, *xy(13.5, a)))
        s = cut(s, cyl(1.25, z0 - 0.1, CH + 0.2, *xy(24.875, 120.0)))
        # Recess the short harness underneath the station shelf; the outer rim stays at 5.5 mm.
        s = cut(s, box(-43.0, -8.10, -27.08, 19.0, 16.20, 4.0))
    elif tag == "B":
        for x in (-15.0, 15.0):
            for y in (-5.0, 5.0):
                s = cut(s, cyl(1.7, z0 - 0.2, CH + 0.2, x, y))
                s = cut(s, cyl(2.84, CH - 2.40, CH + 0.20, x, y))
        for x, y in [(-7.5, -10), (7.5, 10)]:
            s = cut(s, cyl(2, z0 - 0.3, z0 + 4.45, x, y))
        # Radial channel, two open through windows to the connector above.
        s = cut(s, zone(0, 0, 14.0, 8.0, z0 - 0.3, CH + 0.20, 0.85))
        s = cut(s, box(-4.8, 2.0, z0 - 0.25, 9.60, 22.5, 4.25))
        s = cut(s, zone(0, 22.45, 9.6, 5.1, z0 - 0.25, CH + 0.2, 0.6))
    else:
        for a in BOLT:
            s = cut(s, cyl(2.50, z0 - 0.2, CH + 0.2, *xy(25, a)))
        s = cut(s, cyl(3.0, z0 - 0.2, CH + 0.20, 0, -25))
        s = cut(s, cyl(15.85, z0 - 0.2, z0 + 2.35))
    if tag != "B":
        for x in (-9.72, 9.72):
            s = cut(
                s,
                rot(ycyl(1.025, -43, -32.7, x, z0 + hh / 2), -90 if tag == "A" else 0),
            )
    return clean(s)


def elbow(tag):
    end = CH - END_H[TOOLS.index(tag)] - (13.75 if tag == "A" else 10.50)
    opening = box(-7.5, -49.8, -22.35, 15.0, 25.8, 5.45)
    spine = box(-7.5, -49.8, end - 3.33, 15.0, 8.8, -19.10 - end + 3.33)
    if tag == "A":
        # cable exits over a shallow jog before it reaches the outer diameter
        opening = extrude(
            [
                (-7.5, y, z)
                for y, z in [
                    (-24.0, -16.90),
                    (-36.0, -23.0),
                    (-49.80, -23.0),
                    (-49.80, -26.8),
                    (-34.0, -26.8),
                    (-24.0, -22.35),
                ]
            ],
            (15.0, 0.0, 0.0),
        )
        spine = box(-7.5, -49.8, end - 3.33, 15.0, 8.8, -23.1 - end + 3.33)
    s = clean(fuse(opening, spine))
    if tag == "A":
        last = box(-7.5, -49.8, end - 3.37, 15.0, 20.7, 6.74)
    else:
        last = ycyl(6.95, -49.8, -21.55, 0, end)
        last = fuse(last, ycyl(4.50, -21.75, -18.94, 0, end))
    return rot(clean(fuse(s, last)), -90 if tag == "A" else 0)


def cover(tag):
    a = -90 if tag == "A" else 0
    z0 = CH - END_H[TOOLS.index(tag)]
    lo = z0 - (19.25 if tag == "A" else 19.50)
    high = -21.30 if tag == "A" else -15.12
    s = zone(0, -44.85, 24.3, 14.3, lo, high, 2.1)
    s = cut(s, box(-8.26, -50.55, lo + 1.38, 16.52, 18.0, high - 1.40 - lo - 1.38))
    s = cut(s, cyl(39.18, lo - 1, -10))
    z = z0 + END_H[TOOLS.index(tag)] / 2
    for x in (-9.72, 9.72):
        s = fuse(s, box(x - 1.85, -50.85, z - 2.6, 3.70, 13.90, 5.2))
        s = cut(s, ycyl(1.4, -54, -33, x, z))
        s = cut(s, ycyl(2.15, -54, -49.75, x, z))
    s = cut(s, cyl(39.12, lo - 1, -10))
    return rot(clean(s), a)


def rear_cap(extra_depth=0.0):
    # +Y tangential pocket. Side screws clear the USB body. Only the cover changes depth.
    # Width, axial height and attachment are independent of depth.
    end = 49.65 + extra_depth
    s = zone(0, (end + 29) / 2, 45.65, end - 29, -23.37, -9.24, 3.0)
    s = common(s, cyl(end + 2.55, -24, -9))
    s = fillet(s, 0.85, lambda x, y, z: abs(z + 23.37) < 0.001 or abs(z + 9.24) < 0.001)
    s = cut(s, cyl(39.0, -24, -9))
    s = cut(s, box(-16.6, 28.0, -22.15, 33.2, 20.0 + extra_depth, 11.70))
    for x in (-19.8, 19.8):
        s = cut(s, ycyl(1.40, 27.0, 55 + extra_depth, x, -16.3))
        s = cut(s, ycyl(2.22, 40.9, 55 + extra_depth, x, -16.3))
    return clean(s)


def insert_terminal(upper):
    if upper:
        t = zone(0, -13.28, 13.30, 26.44, 10.5, 17.5, 0.50)
        t = fuse(t, cyl(8.0, 8.5, 17.8))
        for n, x, y, r, _ in pads:
            t = fuse(t, cyl(r * 0.8, 8.40, 8.56, x, y))
    else:
        t = fuse(cyl(8.4, -14.9, -9.0), cyl(8.0, -9.1, -8.5))
        for n, x, y, r, _ in pads:
            t = fuse(t, cyl(r * 0.80, -8.56, -8.40, x, y))
    return clean(t)


def c04(tag):
    p = []

    def add(n, s, group, col, m="7075", note=""):
        check(s, n)
        p.append(model_item(n, s, group, col, m, 1, note))

    if tag == "M":
        add("M01_RM75B", wrist_mount(), "arm", "slate")
        add("M02_SplitCover", bootcap(), "arm", "graph")
        for j, x in enumerate((-11.28, 11.28)):
            sh = screw(1.0, 2.10, 1.64, 0, 8.64)
            add(
                "m" + str(j),
                offset(turn(sh, (1, 0, 0), 180), x, -34.05, 18.78),
                "arm",
                "graph",
                "steel",
                "M2.5 x 7 low profile",
            )
        for i, (x, r, col, n) in enumerate(
            [(P_POWER, 3.96, "power", "PWR_ID"), (P_ETH, 3.36, "data", "GbE")]
        ):
            add(
                "M03_" + n,
                ycyl(r, -43.5, -26.50, x, CABLE_Z),
                "trunk",
                col,
                "envelope",
                "Fixed jacket. Strain relief ends at y=-43.5.",
            )
            add(
                "M04_" + n,
                cut(
                    ycyl(r + 0.19, -38.34, -29.7, x, CABLE_Z),
                    ycyl(r, -40, -29, x, CABLE_Z),
                ),
                "arm",
                "rubber",
                "rubber",
            )
        add(
            "M05_Fanout",
            insert_terminal(True),
            "fanout",
            "board",
            "envelope",
            "Potted termination and split to two jackets",
        )
        for i, a in enumerate(DRIVE_ANGLES):
            add(
                "M07_key_" + str(i),
                shear_pin(i, DRIVE_R, a, 4.5, 13.5),
                "arm",
                "silver",
                "17-4",
                "3 x 9. Round and relieved pair",
            )
        add(
            "M06_RMindex",
            cyl(1.988, 14.6, CM + 3.0, *xy(24.5, 45)),
            "arm",
            "silver",
            "17-4",
        )
        for i in range(6):
            fast = fuse(screw(1.985, 3.48, 2.75, 9.45, 9.52), cyl(1.60, 18.9, 22.20))
            add(
                "rm_m4_" + str(i),
                offset(fast, *xy(24.5, 60 * i), 0),
                "arm",
                "dark",
                "steel",
                "Low head M4x10, 3.2 nominal in robot",
            )
        for i, a in enumerate(BOLT):
            add(
                "wm_thread_" + str(i),
                cyl(1.61, 8.95, 16.10, *xy(R_BOLT, a)),
                "arm",
                "dark",
                "steel",
                "continuation of wm M4 x 16",
            )
        return p
    H = END_H[TOOLS.index(tag)]
    end = CH - H
    for i, a in enumerate(DRIVE_ANGLES):
        add(
            "H04_key_" + str(i),
            shear_pin(i, DRIVE_R, a, -13.50, -2.50),
            "case",
            "silver",
            "17-4",
            "3 x 11 dowel spans T01 T02 H01",
        )
        add(
            "H05_key_" + str(i),
            shear_pin(i, P_RING, POD_ANGLES[i], CH - 3.0, CH + 3.0),
            "plate",
            "silver",
            "17-4",
            "3 x 6 dowel for distal plate",
        )
    add("H01_" + tag, case_window(tag), "case", "teal")
    add(
        "N0" + str(TOOLS.index(tag) + 1) + "_" + AIDS[TOOLS.index(tag)],
        backplate(tag),
        "plate",
        "adaptor",
    )
    for i, a in enumerate(BOLT):
        add(
            "tm_thread_" + str(i),
            cyl(1.61, -14.10, -8.95, *xy(R_BOLT, a)),
            "case",
            "dark",
            "steel",
            "continuation of tm M4 x 14",
        )
    if tag == "A":
        add(
            "agx_stop",
            offset(screw(1.22, 2.25, 2.0, end - 2.0, 6.0), *xy(24.875, 120.0), 0),
            "plate",
            "silver",
            "steel",
            "M3 x 4 limit bolt",
        )
        for i, a in enumerate([105 + 60 * j for j in range(6)]):
            s = rev(
                [
                    (0, -3.43),
                    (2.91, -3.43),
                    (1.47, -1.99),
                    (1.47, -0.02),
                    (1.22, -0.01),
                    (1.22, 4.57),
                    (0, 4.57),
                ]
            )
            s = cut(s, poly(1.10, -4, -2.46))
            add(
                "agx_m3_" + str(i),
                offset(s, *xy(13.5, a), end),
                "plate",
                "steel",
                "steel",
                "M3 x 8 countersunk into N01",
            )
    if tag == "C":
        for i, a in enumerate(BOLT):
            s = rev(
                [
                    (0, -7.30),
                    (4.91, -7.30),
                    (4.91, -4.03),
                    (2.97, -4.03),
                    (2.97, -0.02),
                    (2.46, -0.01),
                    (2.46, 5.97),
                    (0, 5.97),
                ]
            )
            s = cut(s, poly(2.36, -7.6, -5.33))
            add(
                "wave_m6_" + str(i),
                offset(s, *xy(25.0, a), end),
                "plate",
                "dark",
                "steel",
                "M6 x 10 low head gauge. 4 mm OEM grip assumed",
            )
        add(
            "wave_index",
            cyl(2.982, end - 3.0, end + 7.0, 0, -25),
            "plate",
            "silver",
            "steel",
        )
    for j, a in enumerate(PR):
        bolt = rev(
            [
                (0, end + 0.3),
                (2.60, end + 0.3),
                (2.60, end + 2.3),
                (1.48, end + 2.30),
                (1.48, CH - 0.02),
                (1.22, CH),
                (1.22, CH + 4.8),
                (0, CH + 4.8),
            ]
        )
        bolt = cut(bolt, poly(1.21, end, end + 1.42))
        add(
            "through_" + str(j),
            offset(bolt, *xy(P_RING, a)),
            "plate",
            "steel",
            "steel",
            "M3 x 10 low" if tag == "C" else "M3 x 8 low",
        )
    if tag == "B":
        for i, (x, y) in enumerate(
            [(x, y) for x in (-15.0, 15.0) for y in (-5.0, 5.0)]
        ):
            s = screw(1.49, 2.60, 2.0, 0.0, 8.0)
            add(
                "dex_screw_" + str(i),
                offset(turn(s, (1, 0, 0), 180), x, y, CH - 0.40),
                "plate",
                "dark",
                "steel",
                "M3x6 low, 2.9 in hand",
            )
        for i, (x, y) in enumerate([(-7.5, -10.0), (7.5, 10.0)]):
            pin = cyl(1.99, end - 1.85, end + 4.15, x, y)
            if i:
                pin = common(
                    pin, offset(rot(tile(0, 0, end, 3.36, 8, 10), 53.13), x, y)
                )
            add("dex_dowel_" + str(i), pin, "plate", "steel", "steel")
    plate = zone(0, 0, 50, 36, -16.10, -14.90, 2.5)
    for x in (-21.4, 21.4):
        for y in (-14.6, 14.6):
            plate = cut(plate, cyl(1.1, -16.5, -14.5, x, y))
            add(
                "post_" + str(int(x)) + "_" + str(int(y)),
                cyl(1.82, -17.35, -16.10, x, y),
                "logic",
                "gold",
                "steel",
                "M2 head space",
            )
    add(
        "J01_BlindFeed",
        insert_terminal(False),
        "logic",
        "dark",
        "envelope",
        "HP14-E vertical tail",
    )
    add(
        "J02_CarrierKeepout",
        plate,
        "logic",
        "board",
        "envelope",
        "50 x 36 x 1.2 carrier",
    )
    add(
        "J03_Mezzanine",
        zone(0, 0, 37.0, 27.0, -19.1, -16.10, 1.0),
        "logic",
        "dark",
        "envelope",
        "3 mm mezzanine allowance",
    )
    add(
        "J04_UCM_E",
        zone(0, 0, 38, 28, -23.1, -19.10, 0.50),
        "logic",
        "processor",
        "envelope",
        "38x28x4 UCM-iMX8M-Plus E reference envelope",
    )
    x, y, w, d = (0.0, -8.5, 15.0, 7.0) if tag == "B" else (0.0, 0.0, 18.0, 16.0)
    add(
        "J05_HeatBridge",
        tile(x, y, -23.3, w, d, 0.40),
        "logic",
        "copper",
        "envelope",
        "Compressible thermal pad to back plate",
    )
    add(
        "J06_Magnetics",
        (
            tile(-22.95, 0, -19.4, 7.2, 22, 6.6)
            if tag == "B"
            else tile(-0.4, 18.1, -19.4, 22, 7.2, 6.6)
        ),
        "logic",
        "data",
        "envelope",
    )
    add(
        "J07_DCDC",
        tile(23, 0, -19.6, 7.7, 21.0, 7.0),
        "logic",
        "power",
        "envelope",
        "Combined power and protection keepout",
    )
    if tag == "B":
        add(
            "J08_USB",
            tile(0, 18.1, -19.6, 16.8, 7.2, 7.0),
            "logic",
            "native",
            "envelope",
            "Local USB host and protected native DC outlet",
        )
        # Rear channel has separate power and USB. OEM isolation cartridge lives only on USB.
        for nm, x, w, co in [
            ("Power", -1.96, 4.92, "power"),
            ("USB", 2.63, 3.60, "native"),
        ]:
            g = box(x - w * 0.5, 0.0, -28.7, w, 24.40, 3.52)
            g = clean(fuse(g, box(x - w * 0.5, -2.3, -29.0, w, 4.40, 3.8)))
            g = clean(fuse(g, box(x - w * 0.5, 20.9, -26.0, w, 3.50, 2.9)))
            if co == "power":
                g = clean(fuse(g, box(x - w * 0.5, 21.70, -23.1, w, 2.70, 1.80)))
            else:
                g = clean(fuse(g, box(x - w * 0.5, 21.70, -23.1, w, 5.6, 5.9)))
            add(
                "B01_" + nm,
                g,
                "pigtail",
                co,
                "envelope",
                "Re-terminated cable in open wireway",
            )
        # Two functional wire paths into the gauge, not a short between host and device sides.
        add(
            "B02_HostTail",
            box(-5.55, 21.70, -20.85, 3.72, 13.95, 4.05),
            "pigtail",
            "data",
            "envelope",
        )
        add(
            "B03_DeviceTail",
            box(0.83, 27.3, -20.85, 3.6, 8.35, 4.05),
            "pigtail",
            "native",
            "envelope",
        )
        add(
            "B04_Isolator",
            zone(0.0, 41.65, ISO_SIZE[0], ISO_SIZE[1], -20.85, -11.85, 1.0),
            "iso",
            "native",
            "envelope",
            "Nominal USB isolator, INCLUDING its connectors. Not OEM dimensions",
        )
        add(
            "B06_Seat",
            zone(0.0, 42.40, 28.0, 11.0, -11.85, -10.45, 0.8),
            "hood",
            "rubber",
            "rubber",
            "Top restraint",
        )
        add(
            "B07_Seat",
            zone(0.0, 42.40, 28.0, 11.0, -22.15, -20.85, 0.8),
            "hood",
            "rubber",
            "rubber",
            "Bottom restraint",
        )
        add(
            "B09_SideCap",
            rear_cap(),
            "hood",
            "graph",
            "PA",
            "Clip-on rear rim cap with two M2.5 screws",
        )
        for j, x in enumerate([-19.8, 19.8]):
            q = rev(
                [
                    (0, 28.90),
                    (0.99, 28.90),
                    (0.99, 34.53),
                    (1.22, 34.54),
                    (1.22, 40.9),
                    (2.12, 40.9),
                    (2.12, 42.70),
                    (0, 42.70),
                ]
            )
            q = cut(q, poly(1.09, 41.55, 43))
            add(
                "hood_screw_" + str(j),
                offset(turn(q, (1, 0, 0), -90), x, 0, -16.3),
                "hood",
                "steel",
                "steel",
                "M2.5 x 12",
            )
    else:
        angle = -90 if tag == "A" else 0.0
        add(
            "J08_" + tag,
            rot(
                tile(
                    0,
                    -19.45 if tag == "C" else -21.55,
                    -19.625,
                    15,
                    9.10 if tag == "C" else 4.90,
                    5.45,
                ),
                angle,
            ),
            "logic",
            "native",
            "envelope",
        )
        add(
            "H02_" + tag + "_loom",
            elbow(tag),
            "pigtail",
            "native",
            "envelope",
            "Molded short lead keepout",
        )
        for j, x in enumerate((-9.72, 9.72)):
            sh = rev(
                [
                    (0, -51.55),
                    (2.07, -51.55),
                    (2.07, -49.75),
                    (1.23, -49.75),
                    (1.23, -38.40),
                    (0.99, -38.38),
                    (0.99, -33.75),
                    (0, -33.75),
                ]
            )
            sh = cut(sh, poly(1.10, -52, -50.45))
            add(
                "hood_screw_" + str(j),
                rot(offset(turn(sh, (1, 0, 0), -90), x, 0, CH - H / 2), angle),
                "hood",
                "steel",
                "steel",
                "M2.5 x 16 low",
            )
        add(
            "H03_" + tag + "_hood",
            cover(tag),
            "hood",
            "graph",
            "PA",
            "Low profile elbow cover",
        )
    return p


def fit():
    d = RES / "fits"
    d.mkdir(parents=True, exist_ok=True)
    for k in "MABC":
        p = c04(k)
        res = pair_check(shapes(p))
        print(k, res, flush=True)
        (d / (k + ".json")).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    fit()
