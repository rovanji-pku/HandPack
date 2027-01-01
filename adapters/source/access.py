"""Check the tool-side installation order with smooth screw and driver gauges."""

from library import *
from assembly import write_groups
from oem_check import intersect, plate_for

# Trial under-head length, nominal head diameter and height, clearance for a straight bit.
RADIAL = {
    "T20": (6, 4.5, 2.5, 3.1),
    "T24": (6, 4.5, 2.5, 3.1),
    "T32R": (6, 5.5, 3.0, 3.4),
    "T38": (6, 5.5, 3.0, 3.4),
    "T48B": (6, 5.5, 3.0, 3.4),
    "T40G": (14, 5.5, 3.0, 3.4),
    "T40A": (12, 7.0, 4.0, 4.0),
    "T40B": (12, 7.0, 4.0, 4.0),
}
AXIAL = {
    "T18W": (8, 5.5, 2.2, 3.0),
    "T23W": (8, 5.5, 2.2, 3.0),
    "T24D": (6, 4.5, 2.0, 2.95),
    "T20D": (6, 3.8, 1.6, 2.65),
    "T30x10": (6, 5.5, 2.0, 3.05),
}


def gauge(s, dims):
    length, d, h, b = dims
    z = plane_z(s)
    k = s["key"]
    if k in RADIAL:
        x = s["spot"][1]
        if s["style"] == "socket":
            h0 = z + s["station"]
            r = {"T32R": 16.0, "T38": 19.0, "T48B": 24.0}[k]
        elif k == "T40G":
            h0 = z + s["station"]
            r = 20.0
        else:
            h0 = z - s["station"]
            r = {"T20": 12.5, "T24": 15.0, "T40A": 20.0, "T40B": 20.0}[k]
        for t in s["angles"]:

            def aimed(rad, l, u):
                return rot(xcyl(rad, l, u, 0, h0), t)

            q = fuse(aimed(s["m"] / 2, x - length, x + 0.03), aimed(d / 2, x, x + h))
            yield q, aimed(b / 2, x + h, 55), aimed(
                d / 2, x - 0.05, x - 0.002
            ), length - x + r
    else:
        for i, (x, y) in enumerate(positions(s)):
            if k == "T23W" and i == 3:
                continue
            f = CH - s["sink"]
            q = fuse(
                cyl(s["m"] / 2, f - length, f + 0.02, x, y), cyl(d / 2, f, f + h, x, y)
            )
            yield q, cyl(b / 2, f + h, CH + 38, x, y), cyl(
                d / 2, f - 0.05, f - 0.002, x, y
            ), length - (f - z)


def audit_paths(export=True):
    # These are passages from the exterior up to the original seating surface.
    # No tool screw length is inferred from a transverse counterbore.
    rows = []
    for k in ["T30R", "T32R"]:
        q = plate_for(k)
        s = family(k)
        z = plane_z(s)
        tab = {"Seat": [item(k, q, "master", "tool")], "Access gauges": []}
        if k == "T30R":
            for i, a in enumerate(s["angles"]):
                axis = z - s["station"]
                tab["Access gauges"].append(
                    item(
                        "Driver" + str(i),
                        rot(xcyl(3.50, 17.0, 45.0, 0.0, axis), a),
                        "driver",
                        "amber",
                        "envelope",
                    )
                )
            tab["Access gauges"].append(
                item(
                    "Cable exit",
                    box(-5.9, -32, z - 8.25, 11.8, 30.0, 8.0),
                    "exit",
                    "placeholder",
                    "envelope",
                )
            )
        else:
            for i, (sh, bit, _, _) in enumerate(gauge(s, RADIAL[k])):
                tab["Access gauges"] += [
                    item("Driver" + str(i), bit, "driver", "placeholder", "envelope"),
                    item("Fastener" + str(i), sh, "gauge", "amber", "envelope"),
                ]
            tab["Access gauges"].append(
                item(
                    "Cable passage",
                    cyl(9.4, z - 0.1, CH + 0.1),
                    "exit",
                    "placeholder",
                    "envelope",
                )
            )
        check0 = pair_check({p["name"]: p["shape"] for v in tab.values() for p in v})
        assert not check0["overlap"], check0
        if export:
            write_groups(tab, LIB / "access" / (k + ".step"))
        rows.append(dict(plate=k, axes=len(s["angles"]), **check0))
    return rows


def o12_gauges(printed=False):
    """Smooth M6 x 20 (tap) or M6 x 25 (nut) gauges from the stock shoulder."""
    z = -10.7
    tip = z + (25 if printed else 20)
    profile = [(0, z - 6), (4.95, z - 6), (5, z - 5.9), (5, z), (2.99, z)]
    if not printed:
        profile.extend([(2.99, -0.045), (2.45, -0.02)])
    profile.extend([(2.99 if printed else 2.45, tip), (0, tip)])
    fast = rev(profile)
    for x, y in positions(family("T50O")):
        yield offset(fast, x, y), cyl(2.95, -45, z - 6, x, y), cyl(5, -40, z, x, y)


def skirt_gauge():
    k = "T50O"
    s = family(k)
    z = plane_z(s)
    # A simple annular gauge shows the clearance around the retained rim.
    rim = rev([(31.7, z), (34.5, z), (34.5, z + 6.5), (31.7, z + 6.5)])
    tab = {
        k: [item(k, plate_for(k), "master", "arm")],
        "Basic ring gauge": [item("69_63.4_by_6.5", rim, "gauge", "pilot", "envelope")],
        "Trial fasteners": [],
    }
    for i, (screw, bit, _) in enumerate(o12_gauges()):
        tab["Trial fasteners"] += [
            item(f"M6_{i+1}", offset(screw, z=z), "gauge", "amber", "envelope"),
            item(
                f"Driver_{i+1}", offset(bit, z=z), "driver", "placeholder", "envelope"
            ),
        ]
    res = pair_check({v["name"]: v["shape"] for items in tab.values() for v in items})
    assert not res["overlap"], res
    write_groups(tab, LIB / "access" / (k + ".step"))


def converter_trial(angle, backoff=0.0):
    """14 mm trial envelope. Stock radial seats have a 90° countersink."""
    # Coordinates along the radial axis. The thread representation steps
    # down inside the Ø2.5 tap core. The major shaft is Ø3 in the converter.
    trial = rev(
        [
            (0, 14.44),
            (1.2, 14.44),
            (1.2, 19.93),
            (1.5, 19.95),
            (1.5, 26.74),
            (3.0, 28.24),
            (3.0, 28.44),
            (0, 28.44),
        ]
    )
    return rot(offset(turn(trial, (0, 1, 0), 90), x=backoff, z=3.5), angle)


def converter_gauge():
    k = "A40G"
    s = family(k)
    face = plane_z(s)
    tab = {k: [item(k, plate_for(k), "master", "arm")], "Trial gauge": []}
    for i, a in enumerate(s["angles"]):
        trial = offset(converter_trial(a), z=face)
        bit = rot(xcyl(1.75, 28.44, 58, 0, face + 3.5), a)
        tab["Trial gauge"] += [
            item(f"CSK_{i+1}", trial, "gauge", "amber", "envelope"),
            item(f"Bit_{i+1}", bit, "driver", "placeholder", "envelope"),
        ]
    stats = pair_check({t["name"]: t["shape"] for row in tab.values() for t in row})
    assert not stats["overlap"], stats
    write_groups(tab, LIB / "access" / "A40G.step")


def run():
    cases = []
    d = LIB / "access"
    d.mkdir(exist_ok=True, parents=True)
    for k, dims in (RADIAL | AXIAL).items():
        s = family(k)
        p = plate_for(k)
        g = list(gauge(s, dims))
        tab = {k: [item(k, p, "master", "tool")], "Screw gauge": [], "Driver axis": []}
        blocked = 0.0
        bearing = []
        for i, (screw0, bit, tip, entry) in enumerate(g):
            tab["Screw gauge"].append(
                item("screw_" + str(i), screw0, "gauge", "amber", "envelope")
            )
            tab["Driver axis"].append(
                item("bit_" + str(i), bit, "gauge", "placeholder", "envelope")
            )
            bearing.append(intersect(tip, p) / 0.048)
            blocked += intersect(bit, p) + intersect(screw0, p)
        # Include adjacent gauge heads, including radial neighbours.
        clash = pair_check({a["name"]: a["shape"] for v in tab.values() for a in v})
        assert (
            not clash["overlap"]
            and blocked < 0.0001
            and min(bearing) > 0.5
            and entry > 0
        ), (k, clash, blocked, bearing)
        row = dict(
            plate=k,
            mode="radial" if k in RADIAL else "before carrier",
            axes=len(g),
            nominal_M=s["m"],
            length=dims[0],
            head_OD=dims[1],
            head_height=dims[2],
            driver_OD=dims[3],
            entry_mm=round(entry, 3),
            seat_area_min_mm2=round(min(bearing), 3),
            interference_mm3=round(blocked, 6),
        )
        cases.append(row)
        # T32R shares the fastener and central cable check below.
        if k != "T32R":
            write_groups(tab, d / (k + ".step"))
        print("Checked access", k, flush=True)
    with (RES / "access.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(cases[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(cases)
    audit_paths()
    converter_gauge()
    skirt_gauge()


if __name__ == "__main__":
    run()
