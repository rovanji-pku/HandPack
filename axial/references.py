"""E66 approach checks against external STEP and visual wrist components.

Use the same registered source files as the R66 study. The E66 native clock
is applied only once, to both adapter geometry and the corresponding reference.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json, csv, math, argparse
import numpy as np
import trimesh as tm
from manual import reference, wrist_fit, surface_fit
from direct import references as prev
from adapters.source.mesh_check import registered, overlap as mesh_hit, move
from handpack.kernel import bbox, mesh, cyl, offset, rot
from .parts import BY_ID, ROOT, ANGLES, HEAD_PLANE, HEAD_R, NUT_PLANE, NUT_T, hardware
from .verify import EPS, load, overlap
from functools import lru_cache

GAPS = (8.0, 4.0, 2.0, 0.5, 0.15, 0.005)
MESH_REFS = {
    "wrist_A": "T29",
    "wrist_B": "T30",
    "gripper_base": "T31",
    "piper_28": "A04",
    "piper_49": "A03",
    "piper_69": "A03",
    "piper_89": "A03",
    "piper_109": "A03",
}


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def jobs(a):
    base = ROOT.parent / "manual"
    for kind, ls in [
        ("arm", read(base / "arm-datums.json")),
        ("mount", reference.CASES),
        ("wrist", wrist_fit.CASES),
        ("inner", read(base / "face-datums.json")),
    ]:
        for c in ls:
            key = c["plate"] if isinstance(c, dict) else c[1]
            if not a.only or key in a.only:
                yield kind, a, c
    for c in surface_fit.CASES:
        if not a.only or c[0] in a.only:
            yield "surface", a, c
    for c in read(ROOT.parent / "adapters/catalog/mesh_registrations.json"):
        key = MESH_REFS.get(c["id"])
        if key and (not a.only or key in a.only):
            yield "registered", a, (key, c["file"], c, 0)


def placed(job):
    kind, args, c = job
    if kind not in ("surface", "registered"):
        name, k, sign, s = prev.body(job)
        return name, k, sign, rot(s, BY_ID[k]["clock"] - prev.BY_ID[k]["clock"])
    k, name, basis, dz = c
    p = BY_ID[k]
    if isinstance(basis, dict):
        m = registered(args.parts, basis)
    else:
        m = surface_fit.read(args.surfaces / name)
        m.vertices = m.vertices @ np.asarray(basis).T + [0, 0, dz]
    sign = 1 if p["side"] == "arm" else -1
    face = p["height"] + p.get("spigot", [0, 0])[1] + p.get("sleeve", 0)
    m.apply_translation([0, 0, sign * face])
    m.apply_transform(
        tm.transformations.rotation_matrix(math.radians(p["clock"]), [0, 0, 1])
    )
    return name, k, sign, m


def bmesh(s):
    v, f = mesh(s)
    return tm.Trimesh(np.array(v).reshape(-1, 3), np.array(f).reshape(-1, 3))


@lru_cache(None)
def bolts():
    return {name: bmesh(q) for name, q in hardware().items()}


def sample(job):
    name, k, sign, s = placed(job)
    q = load(k)
    out = dict(
        plate=k,
        reference=name,
        source=job[0],
        clock_deg=BY_ID[k]["clock"],
        insertion_mm3="",
        stop_mm3="",
        fastener_mm3="",
        status="",
    )
    if isinstance(s, tm.Trimesh):
        if not s.is_volume:
            out["status"] = "surface only"
            return out
        plate = bmesh(q)
        assert plate.is_volume
        hits = [mesh_hit(plate, move(s, sign * g)) for g in (*GAPS, -0.05)]
        near = move(s, sign * 0.005)
        blocked = max(mesh_hit(v, near) for v in bolts().values())
    else:
        hits = [overlap(q, offset(s, z=sign * g)) for g in (*GAPS, -0.05)]
        near = offset(s, z=sign * 0.005)
        bounds = bbox(near)
        blocked = max(
            (
                overlap(v, near)
                for v in hardware().values()
                if not bounds.IsOut(bbox(v))
            ),
            default=0,
        )
    status = (
        "clear" if max([*hits[:-1], blocked]) < EPS and hits[-1] > 0.02 else "review"
    )
    if (
        isinstance(s, tm.Trimesh)
        and max([*hits[:-1], blocked]) < EPS
        and hits[-1] <= 0.02
    ):
        status = "clearance only"
    out.update(
        insertion_mm3=round(max(hits[:-1]), 7),
        stop_mm3=round(hits[-1], 6),
        fastener_mm3=round(blocked, 7),
        status=status,
    )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("parts", "hands", "surfaces"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--arm-cache", type=Path)
    parser.add_argument("--tool-cache", type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.only and not args.out:
        parser.error("Give a scratch file with --out for a partial run")
    with ProcessPoolExecutor(3) as pool:
        rows = []
        for row in pool.map(sample, jobs(args)):
            rows.append(row)
            print(*row.values(), flush=True)
    assert rows and not any(x["status"] == "review" for x in rows)
    if not args.only:
        assert len(rows) == 82
    with (args.out or ROOT / "references.csv").open(
        "w", encoding="utf8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "reference comparisons")


if __name__ == "__main__":
    main()
