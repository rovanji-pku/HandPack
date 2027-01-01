"""Generate compact round plates, oriented fit meshes and assembly examples."""

from .parts import *
from handpack.kernel import write_step, readstep, stl, bbox, solids, volume, common
from manual.build import label_step, volume as precise
from concurrent.futures import ProcessPoolExecutor
import json, sys, csv
import trimesh as tm
from OCP.BRepCheck import BRepCheck_Analyzer

CAD = ROOT / "cad"
PRINT = ROOT / "print"
EXAMPLES = ROOT / "examples"


def build(k):
    p = BY_ID[k]
    a = plate(p)
    name = stem(p)
    dst = CAD / (name + ".step")
    write_step(dst, [a])
    label_step(dst, [name])
    exported = check(readstep(dst), k)
    vol = precise(a)
    assert abs(precise(exported) - vol) < 0.005, k
    # Print the tool on the interface plane with its native seat facing up.
    # The arm's keys face up. Raised OEM registers may require support.
    bed = turn(a, (1, 0, 0), 180)
    slab = bbox(bed).Get()
    bed = offset(bed, z=-slab[2])
    path = PRINT / (name + ".stl")
    stl(path, bed)
    m = tm.load(path, force="mesh", process=True)
    assert m.is_volume and m.body_count == 1 and abs(m.volume / vol - 1) < 0.003, (
        k,
        m.is_watertight,
        m.volume,
        vol,
    )
    return dict(
        id=k,
        file=name,
        side=p["side"],
        outside_mm=p["diameter"],
        height_mm=p["height"],
        clock_deg=p["clock"],
        volume_cc=round(vol / 1000, 3),
        triangles=len(m.faces),
    )


def read(k):
    return check(readstep(CAD / (stem(BY_ID[k]) + ".step")), k)


def assembly(a, t, gap=0, path=None):
    assert a[0] == "A" and t[0] == "T"
    shapes = [offset(read(a), z=gap), read(t)]
    labels = [stem(BY_ID[k]) for k in [a, t]]
    for i, angle in enumerate(ANGLES):
        shapes += [
            place(offset(button(), x=gap * 0.7), angle),
            offset(place(nut(), angle), z=gap),
        ]
        labels.extend([f"ISO7380-1 M3x8 screw {i+1}", f"DIN562 M3 square nut {i+1}"])
    if path is None:
        path = EXAMPLES / (
            "R66_" + a + "_" + t + ("_exploded" if gap else "") + ".step"
        )
    path.parent.mkdir(exist_ok=True, parents=True)
    write_step(path, shapes)
    label_step(path, labels)
    q = readstep(path)
    assert solids(q) == 10 and BRepCheck_Analyzer(q).IsValid()
    return path


def main():
    CAD.mkdir(exist_ok=True, parents=True)
    PRINT.mkdir(exist_ok=True, parents=True)
    keys = sys.argv[1:] or list(BY_ID)
    with ProcessPoolExecutor(3) as pool:
        values = []
        for label, job in zip(keys, [pool.submit(build, k) for k in keys]):
            try:
                values.append(job.result())
                print("Completed", label, flush=True)
            except Exception as e:
                print("Failure", label, repr(e), flush=True)
    if len(keys) != len(values):
        raise SystemExit("Inspect unsuccessful exports")
    f = ROOT / "sizes.json"
    if set(keys) != set(BY_ID) and f.is_file():
        db = {r["id"]: r for r in json.loads(f.read_text()) + values}
        values = [db[k] for k in BY_ID if k in db]
    f.write_text(json.dumps(values, indent=2) + "\n", encoding="utf8", newline="\n")
    for a, t in [("A01", "T02"), ("A03", "T21"), ("A05", "T22"), ("A01", "T03")]:
        if (a in keys or t in keys) and all(
            (CAD / (stem(BY_ID[k]) + ".step")).is_file() for k in [a, t]
        ):
            assembly(a, t)
    if "A01" in keys or "T02" in keys:
        assembly("A01", "T02", 24.0)


if __name__ == "__main__":
    main()
