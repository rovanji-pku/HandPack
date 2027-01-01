"""C04 coupler. Master above XY mate plane. Tool hub remains fixed; collar alone rotates.
Geometry in millimetres. Nominal holes w/out thread helices. See interface register for fit requirements.
"""

from .kernel import *
import csv

CORE = CAD / "coupler"
# x y in a common arm-to-tool view, no mirror; packaged spring cartridges not bare pins.
pads = [
    ("P1", -3.05, 4.50, 1.02, "PWR+ A"),
    ("P2", 0, 4.50, 0.70, "ID_SENSE"),
    ("P3", 3.05, 4.50, 1.02, "PWR+ B"),
    ("P4", -4.60, 1.48, 0.7, "GbE_DA+"),
    ("P5", -1.55, 1.48, 0.70, "GbE_DA-"),
    ("P6", 1.55, 1.48, 0.70, "GbE_DB+"),
    ("P7", 4.60, 1.48, 0.70, "GbE_DB-"),
    ("P8", -4.6, -1.48, 0.70, "GbE_DC+"),
    ("P9", -1.55, -1.48, 0.70, "GbE_DC-"),
    ("P10", 1.55, -1.48, 0.70, "GbE_DD+"),
    ("P11", 4.6, -1.48, 0.70, "GbE_DD-"),
    ("P12", -3.05, -4.5, 1.02, "PWR- A"),
    ("P13", 0, -4.5, 0.7, "ID_RETURN"),
    ("P14", 3.05, -4.5, 1.02, "PWR- B"),
]


def flips(s):
    return turn(s, (1, 0, 0), 180)


def insert_clearance(s, sign):
    # D flat is always on +Y. Captive insulating insert can only be fitted in one orientation.
    seat = rev([(0, -1), (9.60, -1), (9.60, 1.15), (8.75, 1.15), (8.75, 10), (0, 10)])
    if sign < 0:
        seat = flips(seat)
    seat = cut(seat, box(-12, 8.18, -12, 24, 4, 24))
    return cut(s, seat)


def cs(s, positive=True):
    bore = rev([(0, -1), (4.36, -1), (4.36, 0), (2.18, 2.18), (2.18, 10), (0, 10)])
    return drill(s, R_BOLT, BOLT, bore if positive else flips(bore))


def dog(alpha, slot=False):
    # Radial positive-drive lands. Female relief never bottoms; the flat faces seat.
    h = KEY_HALF + (KEY_CLEAR if slot else 0)
    c = K_CHAMFER
    z = K_TIP_LEAD - K_HEIGHT
    floor = -K_HEIGHT - K_BOTTOM
    if slot:
        shape = [
            (-h - c, 0.22),
            (h + c, 0.22),
            (h + c, 0),
            (h, -c),
            (h, floor),
            (-h, floor),
            (-h, -c),
            (-h - c, 0),
        ]
    else:
        shape = [
            (-h, 0.45),
            (h, 0.45),
            (h, z),
            (0.93, -K_HEIGHT),
            (-0.93, -K_HEIGHT),
            (-h, z),
        ]
    u = K_END_RELIEF if slot else 0.0
    a = KEY_R0 - u
    b = KEY_R1 + u
    r = K_END_RAMP
    sx = extrude([(a - 1, y, z) for y, z in shape], (b - a + 2, 0, 0))
    if slot:
        ends = [
            (a - r, 0.3),
            (b + r, 0.3),
            (b + r, 0),
            (b, -r),
            (b, floor - 0.1),
            (a, floor - 0.1),
            (a, -r),
            (a - r, 0),
        ]
    else:
        ends = [
            (a, 0.50),
            (b, 0.50),
            (b, z),
            (b - K_END_TIP, -K_HEIGHT),
            (a + K_END_TIP, -K_HEIGHT),
            (a, z),
        ]
    return rot(
        clean(common(sx, extrude([(x, -4, z) for x, z in ends], (0, 8, 0)))), alpha
    )


def wrist():
    w = rev(
        [
            (0, 0),
            (20.9, 0),
            (22.5, 1.60),
            (22.5, 6.92),
            (35.10, 6.92),
            (35.40, 7.22),
            (35.40, 8.42),
            (34.82, 9),
            (0, 9),
        ]
    )
    for a in TABS:
        lug = rev(
            [
                (20, 0.47),
                (28.96, 0.47),
                (29.50, 1.01),
                (29.50, 3.36),
                (29.21, 3.65),
                (20, 3.65),
            ],
            LUG_ANG * 2,
        )
        w = fuse(w, rot(lug, a - LUG_ANG))
    w = clean(w)
    w = fillet(
        w,
        0.62,
        lambda x, y, z: abs(z - 3.65) < 0.01 and abs(math.hypot(x, y) - 22.50) < 0.015,
    )
    w = insert_clearance(cs(w), 1)
    for x in [-PINS, PINS]:
        w = cut(w, cyl(2.5, -0.1, 7.25, x))
    w = drill(w, DRIVE_R, DRIVE_ANGLES, cyl(1.508, 4.20, 9.2))
    for a in KEYS:
        w = fuse(w, dog(a))
    w = cut(w, cyl(1.44, -0.2, 1.8, *xy(14.05, 27)))
    return w


def socket():
    # tapered pin enters at a gap of 6.4, before any conductive contact
    return rev([(0, 0.9), (5.0, 0.9), (5.0, 0), (2.57, -2.43), (2.57, -7.5), (0, -7.5)])


def hub():
    h = rev([(0, -5.88), (22.5, -5.88), (22.5, -0.28), (22.22, 0), (0, 0)])
    for a in TABS:
        h = fuse(h, sector(21.25, 30.0, -2.98, -0.18, a, 14.0))
    h = clean(h)
    h = fillet(
        h,
        0.70,
        lambda x, y, z: abs(z + 2.98) < 0.01 and abs(math.hypot(x, y) - 22.50) < 0.02,
    )
    h = insert_clearance(cs(h, False), -1)
    h = cut(h, offset(socket(), PINS))
    # Oblong, full 45-deg lead including the parallel sides
    slot = fuse(offset(socket(), -PINS - 0.23), offset(socket(), -PINS + 0.23))
    outline = [
        (-5, 1),
        (-5, 0),
        (-2.57, -2.43),
        (-2.57, -7.5),
        (2.57, -7.5),
        (2.57, -2.43),
        (5, 0),
        (5, 1),
    ]
    slot = clean(
        fuse(slot, extrude([(-PINS - 0.23, y, z) for y, z in outline], (0.46, 0, 0)))
    )
    h = cut(h, slot)
    # Captive cover screws from coupling face
    h = drill(
        h,
        15.5,
        (90, 270),
        rev([(0, -6.2), (1.40, -6.2), (1.40, -1.35), (2.75, 0), (2.75, 0.4), (0, 0.4)]),
    )
    h = drill(h, 26.68, TABS, cyl(3.12, -3.15, -1.52))
    h = drill(h, DRIVE_R, DRIVE_ANGLES, cyl(1.508, -6.2, -2.15))
    for a in KEYS:
        h = cut(h, dog(a, True))
    # C03 reverse-polarity key. Prevent the earlier flat wrist from engaging a new tool.
    h = fuse(
        h,
        offset(
            rev([(0, -0.25), (0.88, -0.25), (0.88, 0.90), (0.48, 1.35), (0, 1.35)]),
            *xy(14.05, 27)
        ),
    )
    return h


def arm_pin():
    return rev(
        [(0, -TIP), (0.64, -TIP), (2.5, -3.32), (2.5, 6.90), (2.30, 7.10), (0, 7.10)]
    )


def wing_plate():
    # 3.12 back web, 7.8 thick load pads engaging flanged receiver
    s = zone(0, 0, 112, 54, -9, -5.88, 3)
    s = fuse(s, cyl(35.6, -9, -5.88))
    for angle in (0, 180):
        ear = prism(
            [(36.6, -27), (53, -27), (56, -24), (56, 24), (53, 27), (36.6, 27)],
            -6.8,
            -1.2,
        )
        s = fuse(s, rot(ear, angle))
    s = clean(s)
    s = fillet(
        s, 1.35, lambda x, y, z: abs(abs(x) - 36.60) < 0.01 and abs(z + 5.88) < 0.02
    )
    s = drill(s, R_BOLT, BOLT, cyl(2.18, -10, -5))
    s = drill(s, DRIVE_R, DRIVE_ANGLES, cyl(1.54, -10, -5))
    s = drill(s, 15.50, (90, 270), cyl(1.025, -10, -5))
    for x in [-PINS, PINS]:
        s = cut(s, cyl(3.10, -7.7, -5.6, x))
    s = cut(s, cyl(9.15, -11, -5))
    # Compact radial bolt cartridge integral in the RH ear.
    boss = box(36.70, -6.8, -2.6, 19.15, 13.6, 5.60)
    s = fuse(s, boss)
    s = cut(s, xcyl(1.56, 36.0, 45.0))
    s = cut(s, xcyl(2.63, 44.05, 56.5))
    s = cut(s, xcyl(2.86, 53.95, 56.6))
    s = cut(s, box(44.9, -1.64, 0, 6.66, 3.28, 5))
    return clean(s)


def collar():
    # upper lip extends across wrist lug (+Z), lower lip supports the hub (-Z).
    h = rev(
        [
            (22.78, -5.62),
            (35.53, -5.62),
            (36, -5.15),
            (36, 6.20),
            (35.52, 6.68),
            (24.15, 6.68),
            (24.15, 3.65),
            (30.94, 3.65),
            (30.94, -3.02),
            (23.38, -3.02),
            (22.78, -3.68),
        ]
    )
    for a in TABS:
        h = cut(h, sector(23.9, 32.05, 3.54, 7, a, WIN))
        # Linear lead 0.4 mm over approx 4 degrees of engagement. Flat load land follows ramp.
        for sign in (-1, 1):
            wedge = extrude(
                [
                    (23.9, sign * y, z)
                    for y, z in [
                        (-0.15, 3.35),
                        (2.10, 3.35),
                        (2.10, 3.65),
                        (-0.15, 4.09),
                    ]
                ],
                (7.02, 0, 0),
            )
            h = cut(h, rot(wedge, a + sign * WIN))
    h = clean(h)
    # reinforced heel under the drive button. Slotted yoke need not rotate the hand.
    foot = prism(
        [(33, -6.0), (41, -4.8), (44, -2.4), (44, 2.4), (41, 4.8), (33, 6.0)],
        -5.50,
        -1.83,
    )
    h = fuse(h, rot(foot, 75))
    h = fuse(h, cyl(3.20, -2.35, 4.27, DX, DY))
    # Receiving hole for dog. Lead-in mouth allows small errors but straight wall takes torque.
    bore = xcyl(1.965, 33.55, 37.0)
    bore = fuse(
        bore,
        turn(
            rev([(0, 35.60), (1.965, 35.60), (2.65, 36.285), (0, 36.285)]),
            (0, 1, 0),
            90,
        ),
    )
    h = cut(h, rot(bore, -STROKE))
    # engraved index line and optical witness for gate readout
    h = cut(h, rot(box(35.7, -0.58, -2.6, 1.2, 1.16, 5.7), -90 - STROKE))
    return h


def csk(d, l):
    # Simplified occupied envelope. No helical threads.
    if d == 4:
        b = rev(
            [(0, 0.10), (4.08, 0.10), (4.08, 0.22), (1.98, 2.32), (1.98, l), (0, l)]
        )
        return cut(b, poly(1.735, 0, 1.69))
    b = rev(
        [
            (0, 0.10),
            (2.48, 0.10),
            (1.22, 1.36),
            (1.22, 5.79),
            (1.00, 5.86),
            (1.0, l),
            (0, l),
        ]
    )
    return cut(b, poly(0.88, 0, 1.05))


def movingbolt():
    b = fuse(xcyl(1.49, 33.85, 44.8), xcyl(2.45, 44.10, 47.97))
    b = fuse(b, cyl(1.40, 1.4, 6.0, 46.5, 0))
    return b


def disc(upper=True):
    # Volume-equivalent coned spring pair in the clamped pose
    s = rev([(1.57, -2.55), (3.0, -3.02), (3.0, -2.74), (1.57, -2.27)])
    return s if not upper else offset(flips(s), 0, 0, -4.54)


def insert():
    s = rev(
        [(0, 0.13), (9.48, 0.13), (9.48, 1.10), (8.64, 1.10), (8.64, 8.5), (0, 8.5)]
    )
    s = cut(s, box(-12, 8.07, -1, 24, 5, 12))
    for n, x, y, r, m in pads:
        s = cut(s, cyl(r + 0.045, 0, 9, x, y))
    return s


def common_parts():
    p = []

    def add(n, s, g, c="steel", mat="17-4", note=""):
        check(s, n)
        p.append(model_item(n, s, g, c, mat, 1, note))

    add(
        "W01_wrist",
        wrist(),
        "wrist",
        "graph",
        "17-4",
        "Three-lug wrist with four torque keys",
    )
    add(
        "T01_hub",
        hub(),
        "hub",
        "teal",
        "17-4",
        "Tool hub with radial slots and two guide bores",
    )
    add(
        "T02_shoe", wing_plate(), "shoe", "light", "17-4", "Tool shoe with pawl housing"
    )
    add(
        "R01_collar",
        collar(),
        "collar",
        "amber",
        "17-4",
        "Bayonet collar with cam and offset drive stud",
    )
    add("P01_plunger", movingbolt(), "plunger", "red", "17-4", "Spring-loaded pawl")
    add(
        "P02_retainer",
        cut(xcyl(2.84, 54.03, 55.74), box(54.92, -4, -0.45, 2, 8, 0.9)),
        "shoe",
        "graph",
        "17-4",
        "Spring end plug",
    )
    # Hollow spring envelope; no thread representation
    add(
        "P03_spring",
        cut(xcyl(2.17, 47.97, 54.03), xcyl(1.79, 47, 55)),
        "coil",
        "silver",
        "SS",
        "Radial spring, occupied envelope",
    )
    for i, a in enumerate(TABS):
        for k in range(2):
            add(
                "B" + str(2 * i + k),
                offset(disc(k), *xy(26.68, a)),
                "spring" + str(k),
                "silver",
                "SS",
                "Disc spring envelope",
            )
    for i, x in enumerate([-PINS, PINS]):
        add(
            "W0" + str(i + 2) + "_guide",
            offset(arm_pin(), x),
            "pin",
            "silver",
            "17-4",
            "Tapered dowel",
        )
    for i, y in enumerate([-15.5, 15.5]):
        add(
            "b" + str(i),
            offset(flips(csk(2.5, 8.5)), 0, y),
            "hub",
            "dark",
            "steel",
            "M2.5 cap screw",
        )
    for sign in (1, -1):
        for i, a in enumerate(BOLT):
            add(
                ("wm" if sign > 0 else "tm") + str(i),
                offset(
                    csk(4, 8.95) if sign > 0 else flips(csk(4, 8.95)), *xy(R_BOLT, a)
                ),
                "wrist" if sign > 0 else "hub",
                "dark",
                "steel",
                "M4 seated screw, select length for the adapter",
            )
    add("C01_wrist_insert", insert(), "iw", "dark", "PEEK", "D-keyed insulator")
    # reflect z only (D key and signals have same world coordinates)
    t = gp_Trsf()
    from OCP.gp import gp_Ax2

    t.SetMirror(gp_Ax2(P(0, 0, 0), gp_Dir(0, 0, 1)))
    add(
        "C02_tool_insert",
        BRepBuilderAPI_Transform(insert(), t, True).Shape(),
        "it",
        "dark",
        "PEEK",
        "Pad carrier",
    )
    for n, x, y, r, m in pads:
        add(
            "w" + n,
            cyl(r, 0.68, 8.40, x, y),
            "iw",
            "silver",
            "Cu",
            m + " spring barrel",
        )
        add(
            "e" + n,
            offset(
                rev(
                    [
                        (0, 0),
                        (r * 0.43, 0),
                        (r * 0.65, 0.1),
                        (r * 0.65, 0.68),
                        (0, 0.68),
                    ]
                ),
                x,
                y,
            ),
            "probes",
            "gold",
            "Cu",
            m + " contact tip",
        )
        add("t" + n, cyl(r, -8.40, 0, x, y), "it", "gold", "Cu", m + " target")
    return p


def assemble(p, state="locked", gap=0):
    d = {}
    for q in p:
        n, g, s = (q[k] for k in ("name", "group", "shape"))
        if g in ["pin", "iw", "wrist", "probes"]:
            s = offset(s, 0, 0, gap)
        elif g == "collar":
            s = rot(s, STROKE if state == "locked" else 0)
        elif g == "plunger" and state != "locked":
            s = offset(s, 3.21)
        elif g == "coil" and state != "locked":
            s = cut(xcyl(2.17, 51.18, 54.03), xcyl(1.79, 50, 55))
        d[n] = s
    return d


def build():
    CORE.mkdir(parents=True, exist_ok=True)
    p = common_parts()
    for st, gap in [("locked", 0), ("open", 10)]:
        d = assemble(p, st, gap)
        r = pair_check(d)
        (RES / ("core_" + st + ".json")).write_text(json.dumps(r, indent=1))
        print(st, r, flush=True)
        write_step(CORE / ("C04_" + st + ".step"), list(d.values()))
        rd = readstep(CORE / ("C04_" + st + ".step"))
        assert solids(rd) == len(d) and BRepCheck_Analyzer(rd).IsValid()
    write_parts(p, CORE / "parts")
    with (RES / "coupler_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "notes"])
        w.writerows(row(q) for q in p)
    with (RES / "contacts.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ID", "X", "Y", "radius", "signal"])
        w.writerows(pads)
    print("mass g", sum(row(q)[5] for q in p))
    # all shapes except the collar in their positions at z=0; moving pin retraction along +X
    (VIEW / "core.json").write_text(json.dumps(obj_parts(p), separators=(",", ":")))


if __name__ == "__main__":
    build()
