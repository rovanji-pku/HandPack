"""Reproducible cross-mating gauges, coupler stacks and the common cassette. No mesh fitting to vendor threads."""

from .dock import *
from .adapters import prof, SPECS, holes, padspec, SC, globalize, gen, OUT
import hashlib
from OCP.BRepTools import BRepTools
import concurrent.futures as futures
from pathlib import Path

STD = CAD / "sets"


def screwset(pr):
    key = pr["id"]
    H, neck, depth, paths, web = padspec(pr)
    M = pr["M"]
    # shanks extend only up to end of the plate. Omitted thread engagements are on the mounting schedule.
    result = {}
    if pr["mode"] == "clear":
        for i, (x, y) in enumerate(holes(pr)):
            head = rev(
                [
                    (0, depth - M),
                    (SC[M][1] - 0.36, depth - M),
                    (SC[M][1] - 0.36, depth),
                    (M / 2, depth),
                    (M / 2, H),
                    (0, H),
                ]
            )
            head = cut(
                head,
                poly(
                    {3: 1.45, 4: 1.74, 5: 2.31, 6: 2.89, 8: 3.47}[M],
                    depth - M - 0.25,
                    depth - 0.45 * M,
                ),
            )
            if pr["side"] == "tool":
                head = offset(flips(head), x, y)
            else:
                head = offset(head, x, y)
            result["dev_" + key + str(i)] = globalize(head, pr)
    for i, (x, y, d, z) in enumerate(pr["pins"]):
        dep = {"RM75B": 3.0, "Wave_W01_R": 2.0, "Dex3_1_R": 1.85}.get(key, 2.0)
        pin = cyl(d / 2 - 0.008, H - z + 0.15, H + dep, x, y)
        if i == 1 and key == "Dex3_1_R":
            # Two flats relieve the line joining the pins. Broad faces normal to the spacing vector.
            cutter = rot(tile(0, 0, H, 3.36, 9, 20), math.degrees(math.atan2(y, x)))
            pin = common(pin, offset(cutter, x, y))
        if pr["side"] == "tool":
            pin = turn(pin, (1, 0, 0), 180)
            pin = offset(pin, 0, 2 * y)
        result["index_" + key + str(i)] = globalize(pin, pr)
    return result


def stage(p):
    d = readstep(OUT / (p["id"] + ".step"))
    w = globalize(d, p)
    return {p["id"]: w, **screwset(p)}


def nominal():
    STD.mkdir(exist_ok=True)
    pp = common_parts()
    main = assemble(pp)
    reports = {}
    arm = stage(prof("RM75B"))
    d = shapes(pp)
    upper = pair_check(arm | main)
    assert not upper["overlap"], upper
    for key in ["PiPER_2F", "Dex3_1_R", "Wave_W01_R"]:
        ap = stage(prof(key))
        final = arm | main | ap
        report = pair_check(final)
        write_step(STD / ("RM75B__" + key + ".step"), list(final.values()))
        q = readstep(STD / ("RM75B__" + key + ".step"))
        check(q, key, False)
        report["readback_solids"] = solids(q)
        report["face_gap_mm"] = 18 + prof("RM75B")["thickness"] + prof(key)["thickness"]
        print(key, report, flush=True)
        reports[key] = report
        assert not report["overlap"] and report["readback_solids"] == len(final)
    (RES / "stacks.json").write_text(json.dumps(reports, indent=2))
    # park all three with respective adapters, one common tool system
    rack = cassette()
    ready = assemble(pp, "open")
    parked = {
        q["name"]: ready[q["name"]]
        for q in pp
        if q["group"] not in ["probes", "iw", "wrist", "pin"]
    }
    entire = [spine()]
    for x, key in zip(BAYS, ["PiPER_2F", "Dex3_1_R", "Wave_W01_R"]):
        item = parked | at(rack) | stage(prof(key))
        checkit = pair_check(item)
        assert not checkit["overlap"], checkit
        entire.extend(
            offset(u, x, 0, -0.05 if k in parked or k in stagekeys(key) else 0)
            for k, u in item.items()
        )
    write_step(STD / "Storage_ABC.step", entire)
    reloaded = readstep(STD / "Storage_ABC.step")
    assert solids(reloaded) == len(entire) and BRepCheck_Analyzer(reloaded).IsValid()


def stagekeys(k):
    return (
        [k]
        + ["dev_" + k + str(i) for i in range(8)]
        + ["index_" + k + str(i) for i in range(2)]
    )


def cycle():
    # Exact nominal solids. Test all moving groups against their counterpart during key handover strokes.
    p = common_parts()
    k = shapes(p)
    d = shapes(cassette())
    st0 = assemble(p, "open")
    mover = [q["name"] for q in p if q["group"] in ("pin", "wrist")]
    log = []

    def examine(test, a, b):
        if bbox(a).IsOut(bbox(b)):
            v = 0.0
        else:
            v = volume(common(a, b))
        log.append([test, round(v, 7)])

    # position and actuation paths
    for a in range(0, 31, 2):
        r = rot(k["R01_collar"], a)
        for n in ["W01_wrist", "T01_hub", "T02_shoe"]:
            examine("twist_%s_%s" % (a, n), r, k[n])
        # travel law for a centred coupling
        examine("yoke_%s" % a, r, offset(d["D07_Fork"], xy(RDRIVE, 75 + a)[0]))
    for dep in [12, 8, 6, 5, 4, 3, 2, 1, 0.5, 0.1, 0]:
        for n in mover:
            for m in ["R01_collar", "T01_hub", "T02_shoe"]:
                examine("insert_%s_%s_%s" % (dep, n, m), offset(k[n], 0, 0, dep), k[m])
    for dep in [0, 0.5, 1.0, 1.8, 2.4, 2.8, 3.21]:
        w = offset(k["P01_plunger"], dep)
        for n in ["T02_shoe", "P02_retainer"]:
            examine("pin_%s_%s" % (dep, n), w, k[n])
        examine("lockpin_" + str(dep), w, rot(k["R01_collar"], 30))
        examine("pull_" + str(dep), w, offset(d["D08_Puller"], dep + 0.65))
        examine(
            "clear_" + str(dep), offset(d["D08_Puller"], dep + 0.65), d["D09_PullDrive"]
        )
    for dep in [0, 2, 4, 6, 8, 10, 12, 14, 16, 17.25]:
        examine("gate_" + str(dep), offset(d["D03_GateR"], z=dep), d["D01_Rail"])
        examine(
            "gateDrive_" + str(dep), offset(d["D03_GateR"], z=dep), d["D04_GateDriveR"]
        )
        examine(
            "gateScrew_" + str(dep),
            offset(d["D03_GateR"], z=dep),
            d["D13_GateSpindleR"],
        )
    for deg in range(-60, 61, 10):
        h = turn(d["D19_Eccentric"], (0, 0, 1), deg, (63.1, 0, 4.8))
        sl = offset(d["D08_Puller"], 1.825 + 2.25 * math.sin(rad(deg)))
        examine("eccSlot" + str(deg), h, sl)
        examine("eccHousing" + str(deg), h, d["D09_PullDrive"])
    for deg in range(0, 14, 2):
        a = turn(d["D15_DrivenR"], (0, 0, 1), deg, (50, -30.3, 0))
        b = turn(d["D16_DriverR"], (0, 0, 1), -deg, (64, -30.3, 0))
        examine("gearR" + str(deg), a, b)
    # Swept envelope along -Y: coupled shoe, arm-side adapter and ring with stationary rack; duplicated rail met by symmetry
    railparts = at(cassette(), True, True)
    for dep in [0, 1, 3, 6, 12, 23, 27, 37, 50, 64, 80, 110]:
        for name in ("T02_shoe", "R01_collar", "P01_plunger", "W01_wrist", "RM75B"):
            moving = offset(
                (
                    stagearm
                    if name == "RM75B"
                    else rot(k[name], 30) if name == "R01_collar" else k[name]
                ),
                0,
                -dep,
                0.19,
            )
            for fx, v in railparts.items():
                if not bbox(v).IsOut(bbox(moving)):
                    examine("extract_%s_%s_%s" % (dep, name, fx), moving, v)
    with open(RES / "brep_sweep.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["feature", "interference_mm3"])
        w.writerows(log)
    bad = [r for r in log if r[1] > 1e-5]
    print("sweep", len(log), "interferences", bad[:25])
    assert not bad


if __name__ == "__main__":
    if "--path-only" not in sys.argv:
        nominal()
    stagearm = stage(prof("RM75B"))["RM75B"]
    cycle()
