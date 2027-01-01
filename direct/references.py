"""Optional R66 contact and tool access audit against original parts.
Use the same unmodified vendor files as the S68 checks. Local caches stay outside Git.
"""

import argparse, sys, math, csv
from pathlib import Path
import numpy as np
from .verify import *
from manual import reference, arm_step, wrist_fit, palm_fit, surface_fit
from handpack.kernel import (
    readstep,
    write_step,
    TopAbs_SOLID,
    TopExp_Explorer,
    mesh,
    bbox,
    solids,
)


def kitcase(folder, row):
    name, k, origin, axis, clock, d, depth = row
    s = readstep(folder / name)
    if k == "T02":
        from OCP.TopAbs import TopAbs_SHELL
        from OCP.ShapeFix import ShapeFix_Solid
        from OCP.TopoDS import TopoDS

        it = TopExp_Explorer(s, TopAbs_SHELL, TopAbs_SOLID)
        for _ in range(11):
            it.Next()
        sh = TopoDS.Shell_s(it.Current())
        assert sh.Closed()
        s = check(ShapeFix_Solid().SolidFromShell(sh))
    if k == "T19":
        s = TopExp_Explorer(s, TopAbs_SOLID).Current()
    return native.mirror_z(reference.align(s, origin, axis, clock))


def body(job):
    kind, args, case = job
    if kind == "arm":
        c = case
        k = c["plate"]
        name = c["file"]
        if args.arm_cache:
            s = readstep(args.arm_cache / (name + ".aligned.step"))
        else:
            s = arm_step.wrist(readstep(args.parts / name), c)
        s = offset(rot(s, c.get("clock_adjust", 0)), z=c.get("axial_adjust", 0))
    elif kind == "mount":
        name, k, *_ = case
        s = kitcase(args.parts, case)
    elif kind == "wrist":
        name, k, *_ = case
        s = native.mirror_z(
            rot(
                wrist_fit.get_wrist(
                    args.tool_cache or args.hands, case, bool(args.tool_cache)
                ),
                case[-1],
            )
        )
    elif kind == "inner":
        name, k = case["file"], case["plate"]
        if args.tool_cache:
            s = native.mirror_z(
                readstep(args.tool_cache / (Path(name).stem + ".mount.stp"))
            )
        else:
            src = readstep(args.hands / name)
            s = compound(
                [
                    arm_step.wrist(src, dict(case, index=i))
                    for i in (case["solids"] or range(solids(src)))
                ]
            )
    p = BY_ID[k]
    sign = 1 if p["side"] == "arm" else -1
    extra = p.get("spigot", [0, 0])[1] + p.get("sleeve", 0)
    s = offset(rot(s, p["clock"]), z=sign * (p["height"] + extra))
    return name, k, sign, s


def radial_access():
    # Enclose the seated screw and a straight bit shank in the same approach.
    return [place(xcyl(1.70, GRIP + HEAD_H, 72), a) for a in ANGLES]


def one(job):
    name, k, sign, s = body(job)
    a = load(k)
    probes = radial_access()
    b = bbox(s)
    blocked = sum(overlap(s, h) for h in probes if not b.IsOut(bbox(h)))
    stops = [overlap(a, offset(s, z=sign * v)) for v in [3.0, 1.0, 0.20, 0.005, -0.05]]
    status = (
        "clear"
        if max(stops[:-1]) < EPS and stops[-1] > 0.02 and blocked < EPS
        else "review"
    )
    return [
        k,
        name,
        job[0],
        round(max(stops[:-1]), 6),
        round(stops[-1], 5),
        round(blocked, 6),
        status,
    ]


def triangulated(s):
    v, f = mesh(s)
    return tm.Trimesh(np.array(v).reshape(-1, 3), np.array(f).reshape(-1, 3))


def meshcase(task):
    folder, c = task
    k, name, basis, dz = c
    p = BY_ID[k]
    if isinstance(basis, dict):
        from adapters.source.mesh_check import registered

        s = registered(folder, basis)
    else:
        s = surface_fit.read(folder / name)
        s.vertices = s.vertices @ np.array(basis).T + np.array([0.0, 0.0, dz])
    sign = 1 if p["side"] == "arm" else -1
    s.apply_translation(
        [
            0.0,
            0.0,
            sign * (p["height"] + p.get("spigot", [0, 0])[1] + p.get("sleeve", 0)),
        ]
    )
    s.apply_transform(
        tm.transformations.rotation_matrix(math.radians(p["clock"]), [0.0, 0.0, 1.0])
    )
    if not s.is_volume:
        return [k, name, "visual", "", "", "", "surface only"]
    a = triangulated(load(k))
    vals = [
        abs(
            tm.boolean.intersection(
                [a, s.copy().apply_translation([0.0, 0.0, sign * t])], engine="manifold"
            ).volume
        )
        for t in [3.0, 1.0, 0.2, 0.005, -0.05]
    ]
    blocked = sum(
        abs(tm.boolean.intersection([triangulated(g), s], engine="manifold").volume)
        for g in radial_access()
    )
    status = "clear" if max(vals[:-1] + [blocked]) < EPS else "review"
    if status == "clear" and vals[-1] < 0.02:
        status = "clearance only"
    return [
        k,
        name,
        "mesh",
        round(max(vals[:-1]), 6),
        round(vals[-1], 5),
        round(blocked, 6),
        status,
    ]


def main():
    q = argparse.ArgumentParser(description=__doc__)
    q.add_argument("parts", type=Path)
    q.add_argument("hands", type=Path)
    q.add_argument("surfaces", type=Path)
    q.add_argument("--arm-cache", type=Path)
    q.add_argument("--tool-cache", type=Path)
    q.add_argument("--only", nargs="+")
    q.add_argument("--out", type=Path)
    a = q.parse_args()
    if a.only and not a.out:
        q.error("Use --out for partial tests")
    rows = []
    for kind, ls in [
        ("arm", json.loads((native.ROOT / "arm-datums.json").read_text())),
        ("mount", reference.CASES),
        ("wrist", wrist_fit.CASES),
        ("inner", json.loads((native.ROOT / "face-datums.json").read_text())),
    ]:
        rows.extend(
            [
                (kind, a, r)
                for r in ls
                if not a.only or (r["plate"] if isinstance(r, dict) else r[1]) in a.only
            ]
        )
    rules = json.loads(
        (ROOT.parent / "adapters/catalog/mesh_registrations.json").read_text(
            encoding="utf8"
        )
    )
    by_ref = {c["id"]: c for c in rules}
    meshes = [
        (a.surfaces, c) for c in surface_fit.CASES if not a.only or c[0] in a.only
    ]
    for k, p in BY_ID.items():
        if "post" in p and (not a.only or k in a.only):
            c = by_ref[p["mating"]["key"]]
            meshes.append((a.parts, (k, c["file"], c, 0)))
    with ProcessPoolExecutor(3) as pool, (a.out or ROOT / "references.csv").open(
        "w", encoding="utf8", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "plate",
                "source",
                "interface",
                "worst_approach_mm3",
                "overtravel_mm3",
                "driver_intrusion_mm3",
                "result",
            ]
        )
        checks = []
        for it in [
            pool.map(one, rows),
            pool.map(meshcase, meshes),
        ]:
            for r in it:
                w.writerow(r)
                f.flush()
                checks.append(r)
                print(r, flush=True)
    assert all(r[-1] != "review" for r in checks)
    print("References checked", len(checks))


if __name__ == "__main__":
    main()
