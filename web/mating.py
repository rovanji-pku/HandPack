"""Only generate display surfaces for licensed source parts with a recorded placement."""

import argparse, sys, hashlib, math
from concurrent.futures import ProcessPoolExecutor
from packing import ROOT, SITE, mesh, asset, np, json

sys.path.insert(0, str(ROOT / "adapters/source"))
import oem_check as oc
import mesh_check as mc
import trimesh as tm
import fast_simplification as fs
from handpack.kernel import mesh as tessellate


def task(args):
    folder, c, vendor = args
    p = folder / c["file"]
    if p.suffix.lower() == ".stl":
        assert hashlib.sha256(p.read_bytes()).hexdigest() == c["sha256"]
        m = mc.mesh(p)
        if c.get("lowest_part"):
            m = min(m.split(), key=lambda a: a.bounds[0, 2])
        m.apply_translation(-np.array(c["centre"]))
        if c.get("flip", True):
            m.apply_transform(tm.transformations.rotation_matrix(math.pi, [1, 0, 0]))
        m.apply_transform(
            tm.transformations.rotation_matrix(math.radians(c["roll"]), [0, 0, 1])
        )
        if c.get("align_distal_facet"):
            idx = next(
                m.facets[t]
                for t in np.argsort(m.facets_area)[::-1]
                if m.face_normals[m.facets[t][0], 2] < -0.999
            )
            normal = np.average(m.face_normals[idx], axis=0, weights=m.area_faces[idx])
            normal /= np.linalg.norm(normal)
            axis = np.cross(normal, [0.0, 0.0, -1.0])
            if np.linalg.norm(axis) > 1e-12:
                m.apply_transform(
                    tm.transformations.rotation_matrix(
                        math.acos(np.clip(-normal[2], -1.0, 1.0)), axis
                    )
                )
            m.apply_translation(
                [0.0, 0.0, -np.median(m.triangles[idx].reshape(-1, 3)[:, 2])]
            )
        verts = m.vertices
        tri = m.faces
    else:
        dig, b = oc.getbody(folder, c["file"])
        assert dig == c["sha256"]
        a = oc.orient(oc.selected(b, c.get("solids")), c)
        verts, tri = tessellate(a)
        verts = np.asarray(verts).reshape(-1, 3)
        tri = np.asarray(tri).reshape(-1, 3)
    if len(tri) > 32000:
        m = tm.Trimesh(verts, tri)
        verts, tri = fs.simplify(
            np.asarray(m.vertices).copy(),
            np.asarray(m.faces, dtype="int32"),
            target_count=24000,
            agg=4,
        )
    key = c["id"]
    k = c["plate"]
    assert np.max(np.abs(verts)) < 201, key
    sc = min(240, int(32750 / np.max(np.abs(verts))))
    p = asset("fit-" + key, [mesh(verts, tri, key, "mating", "mating")], sc)
    print(key, p[2], flush=True)
    return key, dict(plate=k, asset=p, label=c["file"], vendor=vendor)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=type(ROOT))
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    jobs = []
    for name in ["registrations", "mesh_registrations"]:
        for c in json.loads(
            (ROOT / "adapters/catalog" / (name + ".json")).read_text(encoding="utf8")
        ):
            v = None
            for tag, org in [
                ("rm", "RealManRobot/rm_models/"),
                ("piper", "agilexrobotics/agx_arm_urdf/"),
                ("wuji", "wuji-technology/wuji-description/"),
                ("sharpa", "sharpa-robotics/sharpa-urdf-usd-xml/"),
            ]:
                if org in c["source"]:
                    v = tag
            if v:
                jobs.append((args.folder, c, v))
    with ProcessPoolExecutor(args.jobs) as pool:
        db = dict(pool.map(task, jobs))
    (SITE / "mating.json").write_text(
        json.dumps(db, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )
    print(len(db), "interfaces")


if __name__ == "__main__":
    main()
