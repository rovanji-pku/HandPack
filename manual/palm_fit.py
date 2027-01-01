"""Optional STEP fit tests with the wrist plate removed."""

from pathlib import Path
import csv, json, argparse
from concurrent.futures import ProcessPoolExecutor
from handpack.kernel import readstep, offset, compound, cyl, solids
from .parts import ROOT, positions, mirror_z, height
from .build import BY_ID
from .arm_step import wrist
from .verify import load, overlap


def check(job):
    folder, c, cached = job
    k = c["plate"]
    name = c["file"]
    p = BY_ID[k]
    if cached:
        body = readstep(folder / (Path(name).stem + ".mount.stp"))
    else:
        src = readstep(folder / name)
        body = compound(
            [
                mirror_z(wrist(src, dict(c, index=i)))
                for i in (c["solids"] or range(solids(src)))
            ]
        )
    part = mirror_z(load(k))
    seat = height(p) + p["spigot"][1]
    v = overlap(part, offset(body, z=seat + 0.005))
    stop = overlap(part, offset(body, z=seat - 0.05))
    d, h = {
        "T24": (1.95, 3.5),
        "T25": (1.5, 2.9),
        "T26": (2.4, 5),
        "T27": (2.4, 5),
        "T28": (2.4, 5),
    }[k]
    block = 0.0
    bearing = []
    for x, y in positions(p):
        block += overlap(body, cyl(d / 2, -0.1, h, x, y))
        bearing.append(overlap(body, cyl(d / 2 + 0.55, -0.1, h, x, y)))
    ok = max(v, block) < 1e-4 and min(bearing) > 0.3 and stop > 0.2
    return [
        k,
        name,
        len(bearing),
        d,
        h,
        round(v, 6),
        round(block, 6),
        round(min(bearing), 4),
        round(stop, 4),
        "clear" if ok else "inspect",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cached", action="store_true")
    opts = parser.parse_args()
    cases = json.loads((ROOT / "face-datums.json").read_text(encoding="utf8"))
    with ProcessPoolExecutor(2) as pool:
        rows = list(pool.map(check, [(opts.folder, c, opts.cached) for c in cases]))
    with (ROOT / "palm-step.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "plate",
                "reference",
                "positions",
                "probe_diameter_mm",
                "probe_depth_mm",
                "overlap_mm3",
                "blocked_mm3",
                "min_hole_witness_mm3",
                "overtravel_mm3",
                "result",
            ]
        )
        w.writerows(rows)
    for row in rows:
        print(row)
    assert all(row[-1] == "clear" for row in rows)


if __name__ == "__main__":
    main()
