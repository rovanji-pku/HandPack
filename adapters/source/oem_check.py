"""Optional model registration audit. Supply the public STEP references locally.

The local Z axis points at the arm. The reference normal points out of an arm
or into a hand. A right handed rotation maps it to -Z in both cases.
"""

import argparse, hashlib
from concurrent.futures import ProcessPoolExecutor
from library import *
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common

TOL = 1.0e-4
GAP = 0.005
PUSH = 0.050


def frame(u, roll=0.0, first=None):
    u = np.asarray(u, float)
    u = u / np.linalg.norm(u)
    a = (
        np.asarray(first, float)
        if first is not None
        else np.eye(3)[1 if abs(u[0]) > 0.98 else 0]
    )
    x = a - u * np.dot(a, u)
    x = x / np.linalg.norm(x)
    m = np.array([x, np.cross(-u, x), -u])
    c, d = xy(1.0, roll)
    m = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.0]]) @ m
    assert np.isclose(np.linalg.det(m), 1.0)
    return m


def orient(s, case):
    m = frame(case["normal"], case["roll"], case.get("first"))
    t = gp_Trsf()
    t.SetValues(*np.column_stack([m, -m @ case["centre"]]).flatten())
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def closed_shell(body, index):
    # Some exchanges use a surface representation for a genuinely closed part.
    # Reject open shells. No sewing, surface extension or hole filling is used.
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.ShapeFix import ShapeFix_Solid

    ex = TopExp_Explorer(body, TopAbs_SHELL, TopAbs_SOLID)
    for _ in range(index):
        ex.Next()
    sh = TopoDS.Shell_s(ex.Current())
    if not sh.Closed():
        raise ValueError("Open reference shell")
    return check(ShapeFix_Solid().SolidFromShell(sh), "reference")


def selected(body, ids):
    if ids is None:
        return body
    ex = TopExp_Explorer(body, TopAbs_SOLID)
    parts = []
    while ex.More():
        parts.append(TopoDS.Solid_s(ex.Current()))
        ex.Next()
    if not ids:
        raise ValueError("Empty solid list")
    return parts[ids[0]] if len(ids) == 1 else compound([parts[i] for i in ids])


def intersect(a, b):
    op = BRepAlgoAPI_Common(a, b)
    if not op.IsDone() or op.Shape().IsNull():
        raise RuntimeError("common failed")
    return volume(op.Shape())


def cylprobe(p, extra=0.0):
    x, y, z, dx, dy, dz, d = p
    h = math.hypot(dx, dy, dz)
    v = np.array([dx, dy, dz]) / h
    if abs(v[2]) > 0.999999:
        return cyl(d / 2 + extra, min(z, z + dz), max(z, z + dz), x, y)
    return offset(
        turn(cyl(d / 2 + extra, 0, h), (-v[1], v[0], 0), math.degrees(math.acos(v[2]))),
        x,
        y,
        z,
    )


@lru_cache(32)
def plate_for(k):
    return readstep(LIB / ("arms" if k.startswith("A") else "tools") / k / "plate.step")


@lru_cache(2)
def getbody(folder, key):
    path = Path(folder) / key
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    return sha, readstep(path)


def verify(job):
    folder, case = job
    k = case["plate"]
    s = family(k)
    digest, body = getbody(folder, case["file"])
    if case.get("sha256") and digest != case["sha256"]:
        raise ValueError("Different STEP revision for " + case["file"])
    raw = (
        closed_shell(body, case["shell"])
        if "shell" in case
        else selected(body, case.get("solids"))
    )
    m = orient(raw, case)
    assert solids(m)
    z = plane_z(s)
    sign = 1 if s["side"] == "arm" else -1
    part = plate_for(k)
    adjust = 0.0
    if case.get("option") == "S63":
        sep = spacer()
        adjust = -7
        assert intersect(part, sep) < TOL
        part = compound([part, sep])
    if case.get("option") == "R50":
        part = riser()
        adjust = 52
    base = z + adjust
    # Two independent checks on original solid data. The extra push checks that a
    # free-floating part cannot pass solely because it was registered too far away.
    seat = offset(m, z=base + sign * GAP)
    off = offset(m, z=base - sign * PUSH)
    hit = intersect(part, seat)
    mate = intersect(part, off)
    p = case["probes"]
    q = compound(cylprobe(a) for a in p)
    leak = intersect(q, m) if p else 0.0

    # Probe halos test actual surrounding stock. Empty space is not a hole.
    def halo(a):
        # Nested radii guard against coincident outer surfaces at Boolean boundaries.
        for dr in (0.733, 0.400, 1.000):
            v = intersect(cylprobe(a, dr), m)
            if v > 0.005:
                return v
        return 0.0

    witness = min((halo(a) for a in p), default=0.0)
    verdict = (
        "clear"
        if hit < TOL
        and mate > 0.020
        and leak < TOL
        and (witness > 0.005 or (k == "T49G" and not p))
        else "inspect"
    )
    return dict(
        id=case["id"],
        plate=k,
        option=case.get("option", ""),
        reference=case["file"],
        solid_count=solids(m),
        overlap_mm3=round(hit, 6),
        overtravel_mm3=round(mate, 5),
        probes=len(p),
        blocked_mm3=round(leak, 6),
        minimum_witness_mm3=round(witness, 5),
        result=verdict,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = json.loads(
        (ROOT / "catalog" / "registrations.json").read_text(encoding="utf8")
    )
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids or c["plate"] in args.ids]
        if not cases:
            parser.error("No matching registration")
    if args.ids and not args.output:
        parser.error("For partial checks give a separate --output file")
    dest = args.output or RES / "native_geometry.csv"
    with ProcessPoolExecutor(args.jobs) as pool, dest.open(
        "w", encoding="utf8", newline=""
    ) as f:
        bad = []
        for i, r in enumerate(pool.map(verify, [(args.folder, c) for c in cases])):
            if i == 0:
                w = csv.DictWriter(f, list(r), lineterminator="\n")
                w.writeheader()
            w.writerow(r)
            f.flush()
            if r["result"] != "clear":
                bad.append(r["id"])
            print(
                r["id"],
                r["result"],
                *[
                    r[x]
                    for x in [
                        "overlap_mm3",
                        "overtravel_mm3",
                        "blocked_mm3",
                        "minimum_witness_mm3",
                    ]
                ],
                flush=True
            )
    if bad:
        raise SystemExit("Inspect " + ", ".join(bad))


if __name__ == "__main__":
    main()
