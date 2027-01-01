"""Three repeatable side-loading cassettes with a common backbone.
Positive Y points towards the rack, Z points towards arm. All fixed frames remain fixed during replay.
D/E hardware is not a simulated robot arm. OTS actuators, sensors and wire ducts use accommodation envelopes.
"""

from .coupler import *
from .hardware import *

DOCK = CAD / "dock"


def rail_solid():
    # Right-handed rail, mill from one blank. Mirror vertically across yz for left.
    # Deep rib extends to the back; keep the open side unobstructed for wide palm.
    s = box(43, -40, -18.5, 19.2, 118, 9.45)
    s = fuse(s, box(56.3, -40, -17, 5.9, 118, 22.4))
    for y in [8.0]:
        s = fuse(s, box(43, y, -0.85, 14.5, 16, 5.0))
    s = fuse(s, box(42, 27.25, -12, 18, 6, 11))
    # Full-height rail root at y=78
    s = fuse(s, box(42, 33, -29, 23, 45, 44))
    # lead in at the entry of the lower shelf
    s = cut(
        s,
        extrude(
            [(40, -40.3, -8), (40, -37.2, -8), (40, -37.2, -9.05), (40, -40.3, -10.6)],
            (26, 0, 0),
        ),
    )
    # raised bridge for self-holding gate, front keeper retracts with gate
    s = fuse(s, box(56.7, -39.55, 3.0, 5.50, 18.5, 21.0))
    s = fuse(s, box(40.7, -39.55, 24.0, 21.5, 18.5, 8.0))
    s = cut(s, box(45.7, -33.15, 23.0, 8.6, 5.7, 10))
    # M2.5 actuator ears
    for x in (43.4, 60.1):
        for y in (-36.95, -23.65):
            s = cut(s, cyl(1.025, 25, 33, x, y))
    # Hook cassette step. LHS remains available for sensor module.
    s = fuse(s, box(56.3, -10, -8.5, 13.7, 20, 11.45))
    # restore the upper lip region if needed
    s = cut(s, box(56.30, -7.6, 3.0, 17, 15.2, 4))
    for x in (60.0, 67.2):
        for y in (-5, 5):
            s = cut(s, cyl(1.025, -4, 6, x, y))
    for z in (-20, -5, 10):
        s = cut(s, ycyl(2.5, 62, 79, 53.5, z))
    # tapped M3 sensor bosses on side
    for y in (-16, 16, 49):
        s = cut(s, xcyl(1.25, 57, 70, y, 1))
    s = clean(s)
    s = fillet(
        s,
        1.2,
        lambda x, y, z: abs(y - 33) < 0.01 and abs(z + 18.5) < 0.015 and 43 < x < 62,
    )
    return s


def mirrorx(s):
    from OCP.gp import gp_Ax2

    t = gp_Trsf()
    t.SetMirror(gp_Ax2(P(0, 0, 0), gp_Dir(1, 0, 0)))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def mirror(s, k):
    return s if k > 0 else mirrorx(s)


def fork():
    # Y-slot surrounds the stud without lying on top of the hand.
    s = box(-7.42, 36.60, -1.50, 14.84, 58.4, 5.30)
    s = cut(s, box(-3.42, 35.5, -3, 6.84, 9.90, 10))
    for a in (-1, 1):
        s = cut(s, prism([(a * 3.40, 36.40), (a * 4.1, 36.40), (a * 3.4, 38.2)], -2, 5))
    # two external linear guides stabilize the yoke in front of screw
    for y in (55.8, 70.0):
        s = fuse(s, tile(0, y, 1.15, 15.6, 9, 11.5))
        s = cut(s, xcyl(2.6, -10, 10, y, 1.15))
    s = fuse(s, tile(0, 100.0, 1.15, 17, 13, 14))
    s = cut(s, xcyl(5.38, -10, 10, 100, 1.15))
    return clean(s)


def guidefoot():
    h = tile(33, 65.6, 1.15, 8, 24.8, 25)
    for y in [55.8, 70.0]:
        h = cut(h, xcyl(2.52, 28, 40, y, 1.15))
    for z in [-8, 10]:
        h = cut(h, ycyl(1.65, 63, 79, 32, z))
    return h


def motor_base():
    # rear actuator interfaces. 22.6 mm net travel, captive nut. Shaft passes the fork, enclosure slotted.
    s = box(-38, 86, -12.85, 76, 28, 28)
    s = cut(s, box(-29.0, 85, -6.40, 58, 22, 15.1))
    s = cut(s, xcyl(4.17, -40, 40, 100, 1.15))
    for sign in [-1, 1]:
        s = cut(s, xcyl(6.50, 32.90 * sign - 2.50, 32.90 * sign + 2.50, 100, 1.15))
    for x in (-32.0, 32.0):
        for z in (-8, 10):
            s = cut(s, ycyl(2.2, 85, 115, x, z))
            s = cut(s, ycyl(3.55, 109.6, 115, x, z))
    return s


def spine():
    s = box(-231, 78, -50, 462, 8, 80)
    for x in BAYS:
        s = cut(s, box(x - 20.8, 76, -2.7, 41.6, 14, 7.7))
        for k in (-1, 1):
            for z in (-20, -5, 10):
                s = cut(s, ycyl(3.3, 77, 88, x + k * 53.5, z))
                s = cut(s, ycyl(5.3, 79.8, 88, x + k * 53.5, z))
            for z in (-8, 10):
                s = cut(s, ycyl(2.2, 77, 87, x + k * 32, z))
        # windows for plug routing
        for dx in (-28, 28):
            s = cut(s, ycyl(1.25, 77, 85, x + dx, 25.65))
        for k in [-1, 1]:
            s = cut(s, ycyl(5.5, 77, 89, x + k * 17, -22))
        for xx in [-32, 32]:
            s = cut(s, ycyl(3.35, 77, 88, x + xx, -38))
            s = cut(s, ycyl(3.35, 77, 88, x + xx, 22))
    for x in [-223, 223]:
        for z in [-42, 21]:
            s = cut(s, ycyl(1.25, 79, 87, x, z))
    return clean(s)


def cassette():
    p = []

    def ad(n, s, g="fixed", c="steel", mat="7075", desc=""):
        p.append(model_item(n, check(s, n), g, c, mat, 1, desc))

    r = rail_solid()
    for idx, k in enumerate([1, -1]):
        suffix = "R" if k == 1 else "L"
        ad(
            "D0" + str(idx + 1) + "_Rail",
            mirror(r, k),
            c="slate",
            desc="Load rail and support",
        )
        ad(
            "D03_Gate" + suffix,
            mirror(gate_slide(), k),
            "gate" + suffix,
            "red",
            "17-4",
            "M4x0.7 sliding gate and upper lip",
        )
        ad(
            "D04_GateDrive" + suffix,
            mirror(gate_bracket(), k),
            "fixed",
            "graph",
            "7075",
            "Gate drive bracket",
        )
        ad("D05_Foot" + suffix, mirror(guidefoot(), k), c="graph", desc="Guide support")
    for i, y in enumerate([55.8, 70.0]):
        ad(
            "D06_Shaft" + str(i),
            xcyl(2.5, -36.9, 36.9, y, 1.15),
            c="silver",
            mat="17-4",
            desc="Guide shaft",
        )
    ad("D07_Fork", fork(), "drive", "amber", "17-4", "Tangential fork and nut carriage")
    ad(
        "D08_Puller",
        release_follower(),
        "pull",
        "red",
        "17-4",
        "Pawl pusher and cam slot",
    )
    ad(
        "D09_PullDrive",
        release_case(),
        c="graph",
        mat="envelope",
        desc="Eccentric drive envelope",
    )
    ad("D10_Housing", motor_base(), c="slate", desc="Screw bearing support")
    ad(
        "D11_Lead",
        rear_screw(),
        g="lead",
        c="silver",
        mat="steel",
        desc="Tr8x2 spindle with journals and D-flat",
    )
    ad(
        "D12_Motor",
        cut(
            zone(54, 100, 32, 27, -12.35, 14.65, 2),
            cut(xcyl(3.05, 37, 44.35, 100, 1.15), box(38, 102.47, -3, 7, 2, 9)),
        ),
        c="graph",
        mat="envelope",
        desc="Motor envelope with D-shaped input",
    )
    ad(
        "D21_Nut",
        nutroller(),
        g="drive",
        c="amber",
        mat="Cu",
        desc="Tr8x2 nut envelope",
    )
    p.extend(drive_solids())
    return p


def at(p, locked=False, opengate=False):
    d = {}
    for q in p:
        g = q["group"]
        s = q["shape"]
        if g == "drive":
            s = offset(s, -DX if locked else DX)
        elif g.startswith("gate") and opengate:
            s = offset(s, 0, 0, 17.25)
        elif g == "pull":
            s = offset(s, -0.21 if locked else 3.86)
        elif g == "ecc":
            s = turn(
                s,
                (0, 0, 1),
                math.degrees(math.asin(((-0.21 if locked else 3.86) - 1.825) / 2.25)),
                (63.1, 0, 0),
            )
        d[q["name"]] = s
    return d


def run():
    DOCK.mkdir(exist_ok=True, parents=True)
    p = cassette()
    back = spine()
    check(back, "spine")
    parts = common_parts()
    write_parts(p, DOCK / "parts")
    save(DOCK / "parts" / "D00_Spine", back)
    (VIEW / "rack.json").write_text(
        json.dumps(
            obj_parts(p + [model_item("D00_Spine", back, "back", "graph")]),
            separators=(",", ":"),
        )
    )
    reports = {}
    for pos in ["parked", "coupled", "leaving"]:
        lock = pos != "parked"
        st = assemble(parts, "locked" if lock else "open")
        if not lock:
            st = {
                k: v
                for k, v in st.items()
                if next(q["group"] for q in parts if q["name"] == k)
                not in ["wrist", "iw", "probes", "pin"]
            }
        hardware = at(p, lock, pos == "leaving")
        all = {"spine": back, **hardware, **st}
        reports[pos] = pair_check(all)
        print(pos, reports[pos], flush=True)
        write_step(DOCK / (pos + ".step"), list(hardware.values()) + list(st.values()))
        if not lock:
            ensemble = [back] + [
                offset(v, x) for x in BAYS for v in [*hardware.values(), *st.values()]
            ]
            write_step(DOCK / "HandPack_3Bay.step", ensemble)
            check(readstep(DOCK / "HandPack_3Bay.step"), "step test", False)
    with (RES / "dock_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "notes"])
        for q in p:
            q["qty"] = 3
            w.writerow(row(q))
        w.writerow(
            row(model_item("D00_Spine", back, "back", "graph", "7075", 1, "Backplane"))
        )
    (RES / "rack_fit.json").write_text(json.dumps(reports, indent=1))


if __name__ == "__main__":
    run()
