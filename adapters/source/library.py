"""HandPack C05 interface library. Geometry is expressed in one assembly frame, mm.
A = arm side, T = tool side. Parts with prefix ENV are segregated space reservations.
No signal assignments or electronics are inferred from a mechanical pattern.
"""

import csv, json, sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from handpack.cartridge import *
from handpack.ring_support import reinforce, bare_socket, guide_palm
from handpack.assembly_step import Assembly, COLS
from handpack.coupler import assemble, common_parts

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)
FAMILY = Path(__file__).resolve().parents[1] / "catalog" / "families.json"
INDEX = Path(__file__).resolve().parents[1] / "catalog" / "models.json"
LIB = ROOT / "library"
REGISTRY = {x["key"]: x for x in json.loads(FAMILY.read_text(encoding="utf8"))}
COLS.update(
    dict(
        placeholder="30a3b3", feed="db743f", pilot="e6bb70", tool="358080", arm="375772"
    )
)


def family(k):
    return REGISTRY[k]


def circle(r, n, start=0):
    return [xy(r, start + 360.0 * i / n) for i in range(n)]


def positions(s):
    if s["layout"] in ("radial", "lateral"):
        return []
    if not s["n"]:
        return []
    if s.get("points"):
        return s["points"]
    return circle(s["pcd"] * 0.5, s["n"], s.get("phase", 0))


def item(n, g, kind, c, mat="7075", note=""):
    return model_item(n, check(g, n), kind, c, mat, 1, note)


def ref(n, g, note, c="placeholder"):
    return item("ENV_" + n, g, "signal", c, "envelope", note)


def make_direct50(s):
    # Independent 57-deg clocking clears the four W01 threads and the dual cable exit.
    # 10 mm thick. Bore shoulder-to-device grip is 5.75. No reliance on a wrist power port.
    H = 19.0
    a = keyedring(33.0, 9.0, H, 0.42)
    a = clean(fuse(a, zone(0, -31.8, 29.6, 13.4, 9, H, 2.25)))
    for x, y in positions(s):
        a = cut(a, cyl(3.30, 8.8, 19.2, x, y))
        a = cut(a, cyl(5.35, 8.8, 13.25, x, y))
    for r, an, d, depth in s["pins"]:
        a = cut(a, cyl(d * 0.5, H - depth, H + 0.15, *xy(r, an)))
    a = drill(a, R_BOLT, BOLT, cyl(1.65, 8, 17))
    a = drill(a, DRIVE_R, DRIVE_ANGLES, cyl(1.508, 8.9, 13.85))
    a = cut(a, cyl(9.15, 8.86, 18.2))
    a = cut(a, box(-6.95, -26.6, 10.22, 13.9, 26.6, 10.0))
    a = cut(a, box(-15.0, -40, 14.0, 30.0, 10.5, 6))
    for x, r in [(P_POWER, 4.16), (P_ETH, 3.57)]:
        a = cut(a, ycyl(r, -41, -26.5, x, 14.0))
    for x in (-11.28, 11.28):
        a = cut(a, cyl(1.025, 9.56, 15.0, x, -34.05))
    # Concentric land for a confirmed 31.5 H7 female wrist. Do not use this on a proud male pilot.
    return clean(fuse(a, keyedring(15.725, 18.92, 20.50, 0.16)))


def make_reducer(s):
    h = s["plate"]
    d = s["od"]
    b = 19.0
    z = b + h
    if s["key"] == "A80":
        # The wide crown clears the standard 65 mm side shrouds.
        a = rev(
            [
                (0, b),
                (30.6, b),
                (31, b + 0.4),
                (31, b + 6),
                (27, b + 10),
                (27, z - 16),
                (28, z - 15),
                (49.3, z - 15),
                (50, z - 14.3),
                (50, z - 0.7),
                (49.3, z),
                (0, z),
            ]
        )
        a = cut(a, cyl(19.0, b + 8, z + 0.1))
        start = z - 15
    else:
        a = keyedring(d / 2, b, z, 0.38)
        start = b
    # The reducer is secured to the arm first. The standard C04 M01 attaches from below.
    # Keep the screw heads below the plane shared with M01.
    for x, y in circle(24.5, 6):
        a = cut(a, cyl(1.65, b - 0.1, b + 5.40, x, y))
    a = cut(a, cyl(2.0, b - 0.1, b + 3.65, *xy(24.5, 45)))
    for x, y in positions(s):
        a = cut(a, cyl(s["bore"] / 2, start - 0.1, z + 0.15, x, y))
        a = cut(a, cyl(s["head"] / 2, start - 0.15, start + s["sink"], x, y))
    for r, an, d0, dep in s.get("pins", []):
        a = cut(a, cyl(d0 / 2, z - dep, z + 0.1, *xy(r, an)))
    if s.get("port"):
        a = cut(a, cyl(s["port"] / 2, b - 0.15, z + 0.15))
    if s["key"] == "A40G":
        boss = keyedring(s["outer"] / 2, z - 0.3, z + s["skirt"], 0.22)
        boss = cut(boss, box(-24.0, -24.0, z - 0.4, 24 - s["flat"], 48.0, 7.0))
        a = fuse(a, boss)
        inside, outside, reach, span = s["wrap"]
        for angle in (0, 90, 180, 270):
            lip = lip_sector(inside / 2, outside / 2, 0, reach, span)
            a = fuse(a, offset(rot(turn(lip, (1, 0, 0), 180), angle + span / 2), z=z))
        a = cut(a, cyl(s["port"] / 2, b - 0.15, z + 7.0))
        for theta in s["angles"]:
            a = cut(
                a, rot(xcyl(s["bore"] / 2, 11.1, 20.8, 0.0, z + s["station"]), theta)
            )
    if s.get("male"):
        d0, h0 = s["male"]
        a = clean(
            fuse(
                a,
                cut(
                    keyedring(d0 / 2, z - 0.15, z + h0, 0.15),
                    cyl(s["port"] / 2 if s["port"] else 19.0, z - 0.16, z + h0 + 0.1),
                ),
            )
        )
    return clean(a)


@lru_cache(None)
def origin_m():
    return tuple(c04("M"))


def arm_plate(s):
    key = s["key"]
    if key == "A49":
        return next(q["shape"] for q in origin_m() if q["name"] == "M01_RM75B")
    if key == "A49P":
        a = next(q["shape"] for q in origin_m() if q["name"] == "M01_RM75B")
        # The GEN72 reference has a centre recess and omits the external index bore.
        # Keep the circular land solid where it closes the internal cable channel.
        return clean(
            fuse(a, keyedring(s["male"][0] / 2, 18.98, 19 + s["male"][1], 0.16))
        )
    if key == "A50":
        return make_direct50(s)
    return make_reducer(s)


def lip_sector(inner, outer, seat, depth, degrees):
    """Continuous contact flank and a free-end chamfer on a negative Z seat."""
    tip = seat - depth
    return rev(
        [
            (inner, seat + 0.2),
            (inner, tip + 0.28),
            (inner + 0.28, tip),
            (outer - 0.28, tip),
            (outer, tip + 0.28),
            (outer, seat + 0.2),
        ],
        degrees,
    )


def tool_plate(s):
    k = s["key"]
    if k == "T27":
        # Back the slotted rim on its inside and outside. Leave the stock
        # M3 stop at 120° accessible between the two ribs.
        a = backplate("A")
        z = CH - s["plate"]
        ri, ro, reach = s["lip"]
        a = fuse(a, lip_sector(ri / 2, ro / 2, z, reach, 360))
        guide = s["tracks"]
        for start, span in guide["spans"]:
            rib = lip_sector(*guide["radii"], z, guide["depth"], span)
            a = fuse(a, rot(rib, start))
        return clean(a)
    if k == "T30x10":
        return backplate("B")
    if k == "T50":
        return clean(cut(backplate("C"), cyl(12.0, -33.0, -23.3)))
    h = s["plate"]
    z = CH - h
    a = keyedring(39.0, z, CH, 0.5)
    a = drill(a, P_RING, POD_ANGLES, cyl(1.508, CH - 3.40, CH + 0.2))
    a = drill(a, P_RING, PR, cyl(1.70, z - 0.1, CH + 0.1))
    a = drill(a, P_RING, PR, cyl(2.73, z - 0.15, z + 2.30))
    if s["style"] == "nested":
        # Integrate the original S63 function into a short base. The inner
        # face takes axial bearing. External arcs leave the rear screws free.
        lip_i, lip_o, reach, span = s["flanks"]
        bottom = z - s["skirt"]
        a = fuse(a, keyedring(s["land_diameter"] / 2, bottom, z + 0.30, 0.28))
        for i in range(8):
            rim = lip_sector(lip_i / 2, lip_o / 2, z, reach, span)
            a = fuse(a, rot(rim, 45 * i - span / 2))
        a = cut(a, cyl(s["port"] / 2, bottom - 0.2, CH + 0.2))
        for x, y in positions(s):
            a = cut(a, cyl(s["bore"] * 0.5, bottom - 0.2, CH + 0.2, x, y))
    elif s["style"] == "socket":
        # The stem can use the plate thickness. Flat spot faces support radial screw heads.
        seat = z - s["skirt"]
        a = fuse(a, keyedring(s["outer"] / 2, seat, z + 0.5, 0.22))
        a = cut(a, cyl(s["port"] / 2, seat - 0.2, CH + 0.20))
        for deg in s["angles"]:

            def radial(radius, lo):
                return rot(
                    xcyl(radius, lo, s["outer"] / 2 + 0.25, 0.0, seat + s["station"]),
                    deg,
                )

            a = cut(a, radial(s["bore"] / 2, s["port"] / 2 - 0.6))
            a = cut(a, radial(s["spot"][0] / 2, s["spot"][1]))
        if "core" in s:
            # A Ø23 opening passes all the way through the three-lobed stem.
            # Close the annulus behind its projecting end, leaving axial clearance.
            od, bore, reach, depth = s["core"]
            ir, post, lip = bore / 2, od / 2, s["port"] / 2
            heel = seat + depth
            nose = heel - reach
            core = rev(
                [
                    (ir, CH),
                    (ir, nose + 0.26),
                    (ir + 0.26, nose),
                    (post - 0.32, nose),
                    (post, nose + 0.32),
                    (post, heel),
                    (lip + 0.2, heel),
                    (lip + 0.2, CH),
                ]
            )
            a = fuse(a, core)
    elif s["style"] == "ring":
        # The original axial screws already attach the ring to the palm.
        # Raise the contact floor so that the radial heads clear the plate.
        seat = z - s["land"]
        lip = z - s["skirt"]
        ro = s["outer"] / 2
        a = fuse(a, keyedring(ro, lip, z + 0.3, 0.18))
        a = cut(a, cyl(s["throat"] / 2, lip - 0.2, seat))
        a = cut(a, cyl(s["port"] / 2, lip - 0.3, CH + 0.2))
        for ang in s["angles"]:
            for dia, r0 in [(s["bore"], s["throat"] / 2 - 0.4), s["spot"]]:
                a = cut(
                    a, rot(xcyl(dia / 2, r0, ro + 0.4, 0.0, seat - s["station"]), ang)
                )
        if "liners" in s:
            a = reinforce(a, s["liners"], seat, CH)
    elif s["style"] == "wrist":
        # Counterbored radial cuff. For a Wave wrist the end face seats on the floor.
        # The PiPER cap seats on the lip, so the bottom has extra axial clearance.
        lip = z - s["skirt"]
        r = s["outer"] / 2
        a = fuse(a, keyedring(r, lip, z + 0.30, 0.22))
        c = cyl(s["throat"] / 2, lip - 0.1, z + 0.03)
        if k == "T40G":
            c = cut(c, box(-25, -24, lip - 0.2, 25.0 - s["flat"], 48.0, 8))
            # Seat the keyed cap against the lip.
        a = cut(a, c)
        a = cut(a, cyl(s["port"] / 2, lip - 0.1, CH + 0.2))
        if "post" in s:
            # Step the ID by 0.12 per side at the heel. Keep the open
            # sector separate from the through-bore seam in the STEP.
            a = bare_socket(a, s["post"], s["port"] + 0.24, z + 0.03)
        if "nose" in s:
            # The original D-shaped cap carries a concentric Ø24 recess.
            # Keep its shoulder as the only depth stop and leave a Ø19 wire port.
            diameter, reach = s["nose"]
            a = fuse(a, lip_sector(s["port"] / 2, diameter / 2, z + 0.03, reach, 360))
        if k != "T40G":
            a = cut(a, box(-32, -11, lip - 0.1, 21.8, 22.0, s["skirt"] + 0.2))
        for theta in s["angles"]:
            radial_z = lip + s["station"] if k == "T40G" else z + 0.03 - s["station"]
            a = cut(a, rot(xcyl(s["bore"] / 2, 19.3, 30.0, 0.0, radial_z), theta))
            a = cut(
                a, rot(xcyl(s["spot"][0] / 2, s["spot"][1], 42.0, 0.0, radial_z), theta)
            )
    elif s["style"] == "spigot":
        # A male engagement lies inside the hand. It does not lengthen the assembled stack.
        end = z - s["skirt"]
        boss = keyedring(s["outer"] / 2, end, z + 0.25, 0.22)
        if k == "T38P":
            boss = cut(
                boss, box(-23.0, s["flat"], end - 0.1, 46.0, 8.0, s["skirt"] + 0.5)
            )
        if k == "T38O":
            # Cable side of OEM adapter 230100169901 is an open throat.
            boss = cut(boss, prism(s["throat_cut"], end - 0.2, z + 0.32))
        a = fuse(a, boss)
        for ang in s["angles"]:
            a = cut(
                a,
                rot(
                    xcyl(
                        s["bore"] / 2,
                        s["port"] / 2 - 0.4,
                        s["outer"] / 2 + 0.2,
                        0.0,
                        z - s["station"],
                    ),
                    ang,
                ),
            )
        a = cut(a, cyl(s["port"] / 2, end - 0.2, CH + 0.2))
        if k == "T38O":
            for theta in s["angles"]:
                entry = rev([(0, 18.27), (1.65, 18.27), (2.9, 19.52), (0, 19.52)])
                a = cut(
                    a,
                    rot(offset(turn(entry, (0, 1, 0), 90), z=z - s["station"]), theta),
                )
        if k == "T38O":
            a = cut(a, box(0, -10.16, z - 0.12, 16.25, 20.32, s["plate"] + 0.22))
        if "notch" in s:
            w, v = s["notch"]
            a = cut(a, box(-w / 2, -19, end - 0.1, w, 19.0, v))
        if "shield" in s:
            # The factory thin female wrist surrounds the post. Leave a U gate
            # at each native countersink and a wider gap for the connector.
            inside, od, depth = s["shield"]
            ir, r = inside / 2, od / 2
            tip = z - depth
            lip = rev(
                [
                    (ir, z + 0.2),
                    (ir, tip + 0.38),
                    (ir + 0.38, tip),
                    (r - 0.42, tip),
                    (r, tip + 0.42),
                    (r, z + 0.2),
                ]
            )
            w = s["lead_exit"]
            lip = cut(lip, box(-w / 2, -r - 2, tip - 1, w, r + 2, depth + 2))
            for deg in s["angles"]:
                radius = s["gate"] / 2
                cross = z - s["station"]
                gate = fuse(
                    xcyl(radius, ir - 2, r + 1, 0, cross),
                    box(
                        ir - 2,
                        -radius,
                        tip - 1,
                        r - ir + 3,
                        radius * 2,
                        cross - tip + 1,
                    ),
                )
                lip = cut(lip, rot(gate, deg))
            a = fuse(a, lip)
    elif s["style"] == "tongue":
        seat = z - s["skirt"]
        r = s["span"] / 2
        # Separate lateral ears leave a continuous service opening between them.
        for y in [-s["halfspacing"], s["halfspacing"]]:
            ear = zone(0, y, 2 * r, 7.5, seat, z + 0.4, 0.55)
            # Bevel both toe edges clear of the fillets at the base of the wrist fork.
            guard = extrude(
                [
                    (x, y - 5, t)
                    for x, t in [
                        (-r - 1, z + 1),
                        (-r - 1, seat + 2.15),
                        (-r + 1.15, seat),
                        (r - 1.15, seat),
                        (r + 1, seat + 2.15),
                        (r + 1, z + 1),
                    ]
                ],
                (0, 10.0, 0),
            )
            a = fuse(a, common(ear, guard))
            a = cut(a, xcyl(s["bore"] / 2, -r - 0.2, r + 0.2, y, seat + s["station"]))
    else:
        if s.get("port"):
            a = cut(a, cyl(s["port"] * 0.5, z - 0.2, CH + 0.2))
        for x, y in positions(s):
            a = cut(a, cyl(s["bore"] * 0.5, z - 0.25, CH + 0.25, x, y))
            if s.get("head"):
                a = cut(a, cyl(s["head"] * 0.5, CH - s["sink"], CH + 0.20, x, y))
            if s.get("relief"):
                di, de = s["relief"]
                a = cut(a, cyl(di * 0.5, z - 0.2, z + de, x, y))
        if s.get("relief_center"):
            di, de = s["relief_center"]
            a = cut(a, cyl(di / 2, z - 0.1, z + de))
            if k == "T49":
                # Several stock ring bosses blend into the seat with a small root radius.
                a = cut(
                    a,
                    rev(
                        [
                            (0, z - 0.05),
                            (9.55, z - 0.05),
                            (9.08, z + 0.42),
                            (0, z + 0.42),
                        ]
                    ),
                )
    for r, ang, d, dep in s["pins"]:
        a = cut(a, cyl(d / 2, z - 0.1, z + dep, *xy(r, ang)))
    for x, y, d in s.get("aux_xy", []):
        a = cut(a, cyl(d / 2, z - 0.15, CH + 0.1, x, y))
    if s.get("slot"):
        w, b, x, y = s["slot"]
        a = cut(a, zone(x, y, w, b, z - 0.15, CH + 0.1, 0.85))
    if s.get("lip"):
        di, do, hr = s["lip"]
        # The lead sits outside the original disk. It carries no axial load.
        a = fuse(
            a,
            rev(
                [
                    (di / 2, z + 0.15),
                    (di / 2, z - hr + 0.22),
                    (di / 2 + 0.22, z - hr),
                    (do / 2 - 0.24, z - hr),
                    (do / 2, z - hr + 0.24),
                    (do / 2, z + 0.15),
                ]
            ),
        )
    if s.get("pilot"):
        d, hr = s["pilot"]
        a = fuse(
            a,
            rev(
                [
                    (s["port"] / 2, z + 0.18),
                    (s["port"] / 2, z - hr),
                    (d / 2 - 0.2, z - hr),
                    (d / 2, z - hr + 0.2),
                    (d / 2, z + 0.18),
                ]
            ),
        )
    if k == "T20D":
        a = cut(a, cyl(s["window"][0] / 2, z - 0.1, z + s["window"][1]))
    if "cage" in s:
        a = guide_palm(a, s["cage"], z)
    return clean(a)


def stage(s):
    return arm_plate(s) if s["side"] == "arm" else tool_plate(s)


def occupied(s):
    return s["plate"] + s.get("skirt", 0)


def plane_z(s):
    if s["side"] == "arm":
        return 9 + s["plate"] + (10 if s["style"] == "bridge" else 0)
    if s["style"] == "ring":
        return CH - s["plate"] - s["land"]
    if s["style"] == "wrist" and s["key"] != "T40G":
        return CH - s["plate"] + 0.03
    return CH - (s["plate"] if s["style"] == "spigot" else occupied(s))


def arm_components(s, plate):
    k = s["key"]
    parts = [item(k, plate, "master", "arm")]
    for q in origin_m():
        n = q["name"]
        if n == "M01_RM75B":
            if s["style"] == "bridge":
                parts.append(item("C04_M01", q["shape"], "carrier", "slate"))
            continue
        if k == "A49P" and n.startswith("M06"):
            continue
        if k == "A50" and n.startswith(("M06", "rm_m4_")):
            continue
        p = dict(q)
        if n.startswith(("M03", "M05")):
            p["group"] = "signal"
            p["name"] = "ENV_" + n
        parts.append(p)
    if k == "A50":
        for i, (x, y) in enumerate(positions(s)):
            fast = fuse(screw(2.965, 4.96, 3.70, 9.55, 9.40), cyl(2.45, 18.9, 25.25))
            parts.append(
                item(
                    "low_M6_" + str(i), offset(fast, x, y), "hardware", "steel", "steel"
                )
            )
    if k not in ["A49"]:
        z = plane_z(s)
        for r, theta, d, dep in s.get("pins", []):
            parts.append(
                item(
                    "index_optional",
                    cyl(
                        d / 2 - 0.012,
                        z - dep + 0.25,
                        z + s["penetration"],
                        *xy(r, theta)
                    ),
                    "option",
                    "pilot",
                    "17-4",
                    "Confirm index depth before installation.",
                )
            )
    if s["style"] == "bridge":
        origin = 19.0 if k != "A80" else plane_z(s) - 15
        for i, (x, y) in enumerate(positions(s)):
            m = s["m"]
            head = s["head"] * 0.5 - 0.20
            h = s["sink"] - 0.25
            fast = screw(
                m * 0.5 - 0.04, head, h, origin + 0.25, s["sink"] + s["bolt"] - 0.25
            )
            parts.append(
                item(
                    "arm_fastener_" + str(i),
                    offset(fast, x, y),
                    "hardware",
                    "silver",
                    "steel",
                    "Nominal shank. Inspect host thread depth.",
                )
            )
    return parts


@lru_cache(None)
def tw(tag):
    return tuple(c04(tag))


@lru_cache(None)
def shared_wafer():
    return wafer()


def module_parts(s, plate):
    k = s["key"]
    h = s["plate"]
    z = CH - h
    parts = [item(k, plate, "master", "tool")]
    setup = {"T27": "A", "T30x10": "B", "T50": "C"}.get(k)
    for q in tw(setup or "C"):
        n = q["name"]
        if n.startswith(("H04", "H05", "tm_thread")):
            parts.append(q)
        if setup and n.startswith("H01_"):
            parts.append(q)
        if setup and n.startswith(("H03", "B09", "hood_screw_")):
            parts.append(q)
    # For patterns without a legacy housing use the same upper deck with an axial wiring exit.
    if not setup:
        parts.append(item("H01_axial", shared_wafer(), "case", "slate"))
    for j, a in enumerate(PR):
        # M3 shoulder shared across all plates. No fixed screw length until the plate thickness is set.
        ht = 8 if h <= 6.3 else 10 if h <= 8.5 else 12
        depth = ht - (h - 2.3)
        sh = rev(
            [
                (0, z + 0.3),
                (2.6, z + 0.3),
                (2.6, z + 2.3),
                (1.48, z + 2.3),
                (1.48, CH - 0.02),
                (1.22, CH),
                (1.22, CH + depth),
                (0, CH + depth),
            ]
        )
        sh = cut(sh, poly(1.21, z, z + 1.42))
        parts.append(
            item(
                "M3_rear_" + str(j),
                offset(sh, *xy(P_RING, a)),
                "hardware",
                "steel",
                "steel",
                "M3 x " + str(ht) + " low head",
            )
        )
    if setup in ("B", "A"):
        for q in tw(setup):
            if q["name"].startswith(("dex_", "agx_")):
                parts.append(q)
    if k == "T50":
        # Do not populate the Ø6 pin unless the tool has the matching hole.
        # No vendor elbow on this shared assembly. It is a profile-specific removable item.
        parts = [q for q in parts if not q["name"].startswith(("H03", "hood_screw_"))]
    # Dedicated space reservations in the plate cavity; no pin assignments or working interface.
    plate0 = zone(0.0, 0.0, 50.0, 36.0, -16.1, -14.90, 2.5)
    for x in [-21.4, 21.4]:
        for y in [-14.6, 14.6]:
            plate0 = cut(plate0, cyl(1.1, -16.5, -14.7, x, y))
    parts.append(ref("Feedthrough", insert_terminal(False), "Mechanical keep-out only"))
    parts.append(ref("CarrierBlank", plate0, "50 x 36 x 1.2 envelope only"))
    for px, net, co in [(-16.0, "Signal", "placeholder"), (16.0, "Power", "feed")]:
        parts.append(
            ref(
                net,
                tile(px, 0.0, -19.60, 11.5, 25.0, 6.8),
                "Function reserved. No electrical specification.",
                co,
            )
        )
    parts.append(
        ref(
            "Native",
            tile(0.0, 0.0, -19.67, 9.5, 7.5, 7.10),
            "Native lead transition, no pin map",
        )
    )
    if setup == "B":
        for q in tw("B"):
            if q["group"] in ("pigtail", "iso"):
                p = dict(q)
                p.update(group="signal", name="ENV_" + p["name"])
                parts.append(p)
    if setup == "A":
        parts.append(
            ref("AGX_Elbow", elbow("A"), "A wire keep-out only; port side unverified")
        )
    return parts


def spacer():
    # Retain a projecting 63.4 skirt on the AGIBOT O12 reference flange.
    # The four screws pass through the shim into T50. Full engagement needs a new length.
    a = keyedring(31.47, -38.0, -31.0, 0.30)
    a = cut(a, cyl(13.1, -38.3, -30.8))
    return drill(a, 25.0, [45, 135, 225, 315], cyl(3.32, -38.3, -30.8))


def riser():
    # Optional A50-to-A50 arm-side stand-off. Lower tapped pattern is indexed to A50.
    # The second set is rotated by 22.5 degrees. The through windows give straight driver access.
    a = rev(
        [
            (0, 19),
            (32.5, 19),
            (33, 19.5),
            (33, 28.5),
            (32.5, 29),
            (18.5, 29),
            (18.5, 60),
            (32.5, 60),
            (33, 60.5),
            (33, 70.5),
            (32.5, 71),
            (15.725, 71),
            (15.725, 72.3),
            (15.50, 72.5),
            (0, 72.5),
        ]
    )
    a = cut(a, cyl(13.0, 18.85, 72.7))
    a = cut(a, cyl(15.80, 18.85, 20.95))
    a = drill(a, 25.0, [57.0, 147.0, 237.0, 327.0], cyl(2.5, 18.9, 29.1))
    a = cut(a, cyl(3.0, 18.9, 23.5, *xy(25, 102)))
    a = cut(a, cyl(3.0, 66.0, 71.2, *xy(25, 124.5)))
    for x, y in circle(25, 4, 79.5):
        a = cut(a, cyl(5.55, 18.9, 29.2, x, y))
        a = cut(a, cyl(5.35, 59.80, 64.25, x, y))
        a = cut(a, cyl(3.30, 59.85, 71.20, x, y))
    return clean(a)


def families():
    return list(REGISTRY.values())


def integrated_volume(shape):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp

    # Use the same adaptive quadrature on both STEP boundaries. Trimmed
    # cylindrical driver openings can be split differently by a round-trip.
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, 1e-8)
    return abs(props.Mass())


def emit(k):
    s = family(k)
    side = s["side"]
    path = LIB / ("arms" if side == "arm" else "tools") / k
    path.mkdir(exist_ok=True, parents=True)
    plate = stage(s)
    check(plate, k)
    parts = (arm_components if side == "arm" else module_parts)(s, plate)
    res = pair_check(shapes(parts))
    if res["overlap"]:
        raise ValueError([k, res["overlap"]])
    save(path / "plate", plate)
    a = Assembly()
    root = a.group("C05 / " + k)
    layers = {}
    for p in parts:
        typ = p["group"]
        if typ not in layers:
            label = "ENV / space only" if typ == "signal" else typ
            layers[typ] = a.group(label)
            a.inst(root, layers[typ])
        a.inst(layers[typ], a.part(p["name"], p["shape"], p["color"]))
    a.write(path / "module.step")
    q = readstep(path / "plate.step")
    check(q, k)
    t = readstep(path / "module.step")
    valid = BRepCheck_Analyzer(t).IsValid()
    assert valid and solids(t) == len(parts), (k, solids(t), len(parts), valid)
    assert abs(integrated_volume(plate) - integrated_volume(q)) < 0.02
    b = bbox(plate).Get()
    res.update(
        key=k,
        side=side,
        step_ok=valid,
        plate_g_7075=round(integrated_volume(plate) * 0.00281, 3),
        assembly_face_z_mm=plane_z(s),
        z_min=round(b[2], 4),
        z_max=round(b[5], 4),
        signal_only=True,
    )
    (path / "validation.json").write_text(json.dumps(res, indent=1))
    (path / "preview.json").write_text(
        json.dumps(obj_parts(parts), separators=(",", ":"))
    )
    with (path / "parts.csv").open("w", newline="", encoding="utf-8-sig") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "note"])
        w.writerows(row(p) for p in parts)
    print("Checked", k, res["solids"], flush=True)
    return res


def export(keys):
    RES.mkdir(exist_ok=True, parents=True)
    results = []
    for k in keys:
        results.append(emit(k))
    d = LIB / "options"
    d.mkdir(exist_ok=True, parents=True)
    save(d / "S63_O12", spacer())
    save(d / "R50_shoulder", riser())
    # Refresh the summary even when a single existing plate was rebuilt.
    reports = [
        LIB / (v["side"] + "s") / v["key"] / "validation.json" for v in families()
    ]
    if all(p.is_file() for p in reports):
        (RES / "library.json").write_text(
            json.dumps([json.loads(p.read_text()) for p in reports], indent=1)
        )


if __name__ == "__main__":
    export(sys.argv[1:] or list(REGISTRY))
