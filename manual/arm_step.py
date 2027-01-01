"""Measure the selected vendor wrist solid. Accept local STEP inputs only."""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse, csv, json, math
import numpy as np
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from handpack.kernel import readstep, write_step, offset, cyl, compound, rot
from .parts import ROOT, positions, xy
from .build import BY_ID
from .verify import load, overlap


def wrist(src, c):
    direction = np.asarray(c["normal"], float)
    direction /= np.linalg.norm(direction)
    e = np.eye(3)[int(abs(direction[0]) > 0.98)]
    r = np.asarray(c.get("first", e))
    x = r - np.dot(r, direction) * direction
    x = x / np.linalg.norm(x)
    cs, sn = xy(1, c["roll"])
    m = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]]) @ np.array(
        [x, np.cross(-direction, x), -direction]
    )
    tr = gp_Trsf()
    tr.SetValues(*np.column_stack([m, -m @ c["centre"]]).flatten())
    ex = TopExp_Explorer(src, TopAbs_SOLID)
    for _ in range(c["index"]):
        ex.Next()
    return BRepBuilderAPI_Transform(ex.Current(), tr, True).Shape()


def run(job):
    folder, cache, c = job
    k = c["plate"]
    p = BY_ID[k]
    fn = cache / (c["file"] + ".aligned.step") if cache else None
    if fn and fn.exists():
        s = readstep(fn)
    else:
        s = wrist(readstep(folder / c["file"]), c)
        if fn:
            write_step(fn, [s])
    # The bolt origin on some force-sensing versions is 0.50 behind the
    # front of the pads. Rotate symmetric bolt sets to put the pin at -Y.
    s = offset(rot(s, c.get("clock_adjust", 0)), z=c.get("axial_adjust", 0))
    plate = load(k)
    t = p.get("height", 11)
    contact = overlap(plate, offset(s, z=t + 0.005))
    stop = overlap(plate, offset(s, z=t - 0.05))
    dia, depth = {
        "A01": (3.2, 3.2),
        "A09": (3.2, 3.2),
        "A02": (3.2, 3.1),
        "A05": (4.9, 5.5),
        "A07": (6.7, 7.5),
    }[k]
    q = overlap(s, compound([cyl(dia / 2, -0.1, depth, x, y) for x, y in positions(p)]))
    pin = 0
    if p.get("pins"):
        x, y, d, _ = p["pins"][0]
        pin = overlap(s, cyl((d - 0.10) / 2, -0.1, 2.0, x, y))
    status = (
        "review"
        if contact > 1e-4 or stop < 1 or q > 1e-4
        else ("omit pin" if pin > 1e-4 else "clear")
    )
    if not p.get("pins") and status == "clear":
        status = "clear without pin"
    return [
        c["file"],
        k,
        round(contact, 5),
        round(stop, 4),
        dia,
        depth,
        round(q, 5),
        round(pin, 5) if p.get("pins") else "",
        status,
        c["source"],
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument(
        "--cache",
        type=Path,
        help="Optional private cache for fixed source revisions and registrations.",
    )
    args = ap.parse_args()
    if args.cache:
        args.cache.mkdir(exist_ok=True)
    cases = json.loads((ROOT / "arm-datums.json").read_text(encoding="utf8"))
    with ProcessPoolExecutor(3) as pool, (ROOT / "arm-step.csv").open(
        "w", newline="", encoding="utf8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "reference",
                "plate",
                "overlap_mm3",
                "overtravel_mm3",
                "probe_diameter_mm",
                "probe_length_mm",
                "bolt_overlap_mm3",
                "pin_overlap_mm3",
                "screen",
                "source",
            ]
        )
        for row in pool.map(run, [(args.folder, args.cache, c) for c in cases]):
            print(row[:-1], flush=True)
            w.writerow(row)
            f.flush()


if __name__ == "__main__":
    main()
