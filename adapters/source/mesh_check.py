"""Optional checks against watertight supplier STL models, using manifold3d."""

from pathlib import Path
import sys, math, json, csv, hashlib, argparse
import numpy as np
import trimesh as tm

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "catalog"
F = {
    x["key"]: x for x in json.loads((CAT / "families.json").read_text(encoding="utf8"))
}


def circle(r, a):
    t = math.radians(a)
    return [r * math.cos(t), r * math.sin(t)]


def mesh(f):
    m = tm.load(f, force="mesh", process=True)
    if max(m.extents) < 1:
        m.apply_scale(1000)
    if not m.is_volume:
        raise ValueError(f)
    return m


def move(m, z):
    return m.copy().apply_translation([0, 0, z])


def overlap(u, v):
    b = tm.boolean.intersection([u, v], engine="manifold")
    return max(0.0, float(b.volume)) if len(b.faces) else 0.0


def gauge(p, dplus=0.0):
    a, b, d = p
    return tm.creation.cylinder(radius=(d + dplus) / 2, segment=[a, b], sections=48)


def registered(folder, c, save_hash=False):
    file = folder / c["file"]
    h = hashlib.sha256(file.read_bytes()).hexdigest()
    if save_hash:
        c["sha256"] = h
    if h != c["sha256"]:
        raise ValueError("Different file revision for " + str(file))
    m = mesh(file)
    if c.get("lowest_part"):
        m = min(m.split(), key=lambda a: a.bounds[0, 2])
    m = m.apply_translation(-np.array(c["centre"]))
    if c.get("flip", True):
        m.apply_transform(tm.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    m.apply_transform(
        tm.transformations.rotation_matrix(math.radians(c["roll"]), [0, 0, 1])
    )
    if c.get("align_distal_facet"):
        # J6/J7 meshes can be exported in slightly tilted link frames. Locate the
        # largest planar distal face and use its actual normal and axial intercept.
        idx = next(
            m.facets[t]
            for t in np.argsort(m.facets_area)[::-1]
            if m.face_normals[m.facets[t][0], 2] < -0.999
        )
        normal = np.average(m.face_normals[idx], axis=0, weights=m.area_faces[idx])
        normal /= np.linalg.norm(normal)
        assert normal[2] < -0.999
        axis = np.cross(normal, [0.0, 0.0, -1.0])
        if np.linalg.norm(axis) > 1e-12:
            m.apply_transform(
                tm.transformations.rotation_matrix(
                    math.acos(np.clip(-normal[2], -1.0, 1.0)), axis
                )
            )
        face = m.triangles[idx].reshape(-1, 3)
        assert np.ptp(face[:, 2]) < 0.003
        m.apply_translation([0.0, 0.0, -np.median(face[:, 2])])
    return m


def test(folder, c, save_hash=False):
    k = c["plate"]
    m = registered(folder, c, save_hash)
    path = ROOT / "library" / ("arms" if k[0] == "A" else "tools") / k
    plate = mesh(path / "plate.stl")
    z = json.loads((path / "validation.json").read_text())["assembly_face_z_mm"]
    sign = 1 if k[0] == "A" else -1
    hits = [overlap(plate, move(m, z + sign * g)) for g in [0.005, -0.05]]
    probes = c["probes"]
    blocked = sum(overlap(gauge(p), m) for p in probes)
    min_wall = min(overlap(gauge(p, 1.70), m) for p in probes)
    result = (
        "clear"
        if hits[0] < 1e-4 and hits[1] > 0.02 and blocked < 1e-4 and min_wall > 0.01
        else "inspect"
    )
    return dict(
        id=c["id"],
        plate=k,
        reference=c["file"],
        overlap_mm3=round(hits[0], 5),
        overtravel_mm3=round(hits[1], 4),
        probes=len(probes),
        blocked_mm3=round(blocked, 6),
        minimum_witness_mm3=round(min_wall, 5),
        result=result,
    )


def run(folder, cases, dest, save_hash=False):
    bad = []
    with dest.open("w", newline="", encoding="utf8") as f:
        for i, c in enumerate(cases):
            row = test(folder, c, save_hash)
            if not i:
                w = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                w.writeheader()
            w.writerow(row)
            f.flush()
            print(c["id"], *list(row.values())[3:], flush=True)
            if row["result"] != "clear":
                bad.append(c["id"])
    return bad


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    cases = json.loads((CAT / "mesh_registrations.json").read_text(encoding="utf8"))
    bad = run(args.folder, cases, ROOT / "results" / "mesh_geometry.csv")
    if bad:
        raise SystemExit("Inspect " + ", ".join(bad))
