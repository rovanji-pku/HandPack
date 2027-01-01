"""Two-sided adapter generator. Positive local depth is AWAY from C02 and toward OEM.
Input XY always uses assembled common axes looking down from the wrist. No hand-side mirror.
Examples: python -m handpack.adapters  |  python -m handpack.adapters --spec my-profile.json
"""

import json, csv, sys, re, argparse
from .kernel import *

OUT = CAD / "adapters"
SPECS = json.loads((ROOT.parent / "hardware" / "profiles.json").read_text())


def prof(key):
    return next(a for a in SPECS if a["id"] == key)


# [clearance radius, head counterbore radius, head recess, form tapping pilot radius, tap usable]
SC = {
    3: (1.72, 2.96, 3.48, 1.25, 5.2),
    4: (2.22, 3.82, 4.52, 1.65, 7.5),
    5: (2.72, 4.68, 5.5, 2.1, 8.3),
    6: (3.32, 5.6, 6.55, 2.5, 9.5),
    8: (4.45, 7.1, 8.6, 3.4, 12.0),
}


def holes(p):
    if "xy" in p:
        return p["xy"]
    return [
        xy(0.5 * p["pcd"], p["angle"] + 360 * i / p["count"]) for i in range(p["count"])
    ]


def padspec(p):
    if not re.fullmatch(r"[A-Za-z0-9_]+", p["id"]):
        raise ValueError("bad id")
    if p["side"] not in ["arm", "tool"] or p["mode"] not in ["tap", "clear"]:
        raise ValueError("side or mode")
    rad0 = p["diameter"] / 2.0
    h = p["thickness"]
    if rad0 < 25 or h < 11 or rad0 > 74:
        raise ValueError("Outside validated parametric envelope")
    rise = (38.0 if p["side"] == "arm" else 24.0) if rad0 > 40.5 else 0
    H = rise + h
    # holes: x y radius free_depth_start end name. Use intended thread major diameter for wall checks.
    paths = []
    for a in BOLT:
        paths.append((*xy(R_BOLT, a), 2.0, 0, 8.0, "C02_M4"))
    m = p["M"]
    cr, br, dp, tr, td = SC[m]
    dp = 5.2 if p["id"] == "RM75B" else dp
    if p["id"] == "Dex3_1_R":
        dp = 3.9
    for x, y in holes(p):
        if p["mode"] == "clear":
            paths += [
                (x, y, br, rise, rise + dp, "head"),
                (x, y, cr, rise + dp, H, "thru"),
            ]
            if rise and math.hypot(x, y) - br < 28:
                raise ValueError("head clashes with neck")
        else:
            paths.append((x, y, m * 0.5, H - td, H, "tap"))
    for x, y, d, dep in p["pins"]:
        paths.append((x, y, d / 2, H - dep, H, "dowel"))
    paths.append((0, 0, 9.15, 0, H, "cable"))
    if p["boss"]:
        paths.append((0, 0, p["boss"][0] / 2, H - p["boss"][1], H, "pilot"))
    wall = 100
    errors = []
    for i, (x, y, r, z1, z2, f) in enumerate(paths):
        bound = 26 if rise and z1 < rise and f != "cable" else rad0
        rim = bound - r - math.hypot(x, y)
        wall = min(wall, rim)
        if rim < 1.55:
            errors.append(("rim", f, rim))
        px, py = xyrotate(x, y, -p["exit"])
        if f not in ("pilot", "cable") and z2 > H - 4.05 and px >= 0:
            gap = abs(py) - 4.0 - r
            wall = min(wall, gap)
            if gap < 1.0:
                errors.append(("leadout", f, round(gap, 3)))
        for X, Y, R, Z1, Z2, F in paths[:i]:
            dist = math.hypot(X - x, Y - y)
            if dist < 0.001 and set([F, f]) in [{"head", "thru"}, {"cable", "pilot"}]:
                continue
            web = dist - r - R
            gap = max(z1 - Z2, Z1 - z2)
            rem = (
                math.hypot(max(web, 0), max(gap, 0))
                if max(web, gap) > 0
                else max(web, gap)
            )
            wall = min(wall, rem)
            if rem < 0.99:
                errors.append((f, F, round(rem, 3)))
    if errors:
        raise ValueError((p["id"], "use other phase/dimensions", errors[:5]))
    return H, rise, dp, paths, round(wall, 3)


def gen(p):
    H, lift, dp, _, wall = padspec(p)
    R = p["diameter"] / 2
    M = p["M"]
    cr, br, _, tr, td = SC[M]
    s = rev(
        [
            (0, lift),
            (R - 0.58, lift),
            (R, lift + 0.58),
            (R, H - 0.58),
            (R - 0.58, H),
            (0, H),
        ]
    )
    if lift:
        s = clean(fuse(s, cyl(26, 0, lift + 0.2)))
        s = fillet(
            s,
            1.5,
            lambda x, y, z: abs(z - lift) < 1e-3 and abs(math.hypot(x, y) - 26) < 0.01,
        )
    s = cut(s, cyl(9.15, -1, H + 1))
    for a in BOLT:
        s = cut(s, cyl(1.65, -0.2, 8.0, *xy(R_BOLT, a)))
    if p["boss"]:
        s = cut(s, cyl(p["boss"][0] / 2, H - p["boss"][1], H + 0.2))
    if p["mode"] == "clear":
        for x, y in holes(p):
            s = cut(s, cyl(cr, lift - 0.5, H + 0.2, x, y))
            s = cut(s, cyl(br, lift - 0.7, lift + dp, x, y))
    else:
        for x, y in holes(p):
            s = cut(s, cyl(tr, H - td, H + 0.2, x, y))
    for x, y, d, h in p["pins"]:
        s = cut(s, cyl(d / 2, H - h, H + 0.3, x, y))
    # routed side harness groove, roof is the adjacent flange surface
    s = cut(s, rot(box(0, -4, H - 4.05, R + 2, 8, 5), p["exit"]))
    if p["side"] == "tool":
        from OCP.gp import gp_Ax2

        t = gp_Trsf()
        t.SetMirror(gp_Ax2(P(0, 0, 0), gp_Dir(0, 0, 1)))
        s = BRepBuilderAPI_Transform(s, t, True).Shape()
    return check(s, p["id"])


def globalize(s, p):
    return offset(s, z=9 if p["side"] == "arm" else -9)


def make_set(specs):
    OUT.mkdir(exist_ok=True, parents=True)
    lines = []
    data = []
    allj = []
    for p in specs:
        H, lift, dp, paths, wall = padspec(p)
        s = gen(p)
        ID = p["id"]
        save(OUT / ID, s)
        q = readstep(OUT / (ID + ".step"))
        check(q, ID)
        assert abs(volume(s) - volume(q)) < 0.02
        mass = volume(q) * 0.00281
        lines.append(
            [
                ID,
                p["side"],
                H,
                wall,
                round(mass, 2),
                p["mode"],
                p["M"],
                len(holes(p)),
                p.get("pcd"),
                p["note"],
            ]
        )
        allj.append(
            dict(
                profile=p,
                H=H,
                lift=lift,
                wall=wall,
                head=dp,
                mass=mass,
                holes=holes(p),
                features=paths,
            )
        )
        if ID in ("RM75B", "PiPER_2F", "Dex3_1_R", "Wave_W01_R"):
            data.append(dict(n=ID, g="adapter", c="adaptor", **obj(globalize(s, p))))
        print(ID, H, wall, mass, flush=True)
    if specs == SPECS:
        (VIEW / "adapters.json").write_text(json.dumps(data, separators=(",", ":")))
        (RES / "features.json").write_text(json.dumps(allj, indent=1))
        with (RES / "adapter_check.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as f:
            w = csv.writer(f)
            w.writerow(
                "ID side H_mm screened_web_mm nominal_mass_g device_mode metric count PCD_mm notes".split()
            )
            w.writerows(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", type=Path)
    a = ap.parse_args()
    p = SPECS if a.spec is None else json.loads(a.spec.read_text(encoding="utf8"))
    make_set(p if isinstance(p, list) else [p])
