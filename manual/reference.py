"""Optional check against local OEM STEP files. See references.csv for source filenames."""

from pathlib import Path
import sys, csv
from concurrent.futures import ProcessPoolExecutor
from handpack.kernel import readstep, offset, rot, turn, cyl, compound
from .parts import ROOT, positions, height, mirror_z
from .build import BY_ID
from .verify import load, overlap

# Local cache name, plate, mount origin in manufacturer coordinates, outward
# normal, clock angle, probe diameter, probe insertion from the device datum.
CASES = [
    ("ry-h1-16_2.step", "T20", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h1-16-a2_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h2_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h5_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h2-a1_2.step", "T12", (0, 0, 0), "Z", 0, 2.5, 5),
    ("ry-h2-w0611_2.step", "T12", (0, 0, 0), "Z", 0, 2.5, 5),
    ("ry-h6_2.step", "T13", (0, 0, 0), "Z", 0, 2, 5),
    ("ry-h7_1.step", "T14", (-2, 0, 0), "X", 0, 2, 14),
    ("omni1_0.step", "T09", (2.5, 0, 0), "X", 0, 6, 10.7),
]


def align(s, origin, axis, clock):
    s = offset(s, *[-v for v in origin])
    if axis == "X":
        s = turn(s, (1, 1, 1), -120)
    elif axis == "Y":
        s = turn(s, (1, 0, 0), 90)
    elif axis == "-Y":
        s = turn(s, (1, 0, 0), -90)
    elif axis != "Z":
        raise ValueError(axis)
    return rot(s, clock)


def examine(job):
    folder, case = job
    name, k, origin, axis, clock, d, depth = case
    p = BY_ID[k]
    part = mirror_z(load(k))
    seat = height(p) + p.get("spigot", [0, 0])[1] + p.get("sleeve", 0)
    src = readstep(folder / name)
    body = align(src, origin, axis, clock)
    # A 5 micron offset separates coincident faces. A deliberate overtravel
    # tests that material really seats on the datum.
    v = overlap(part, offset(body, z=seat + 0.005))
    seat_test = overlap(part, offset(body, z=seat - 0.05))
    probes = compound([cyl(d / 2, -0.1, depth, x, y) for x, y in positions(p)])
    blocked = overlap(probes, body)
    verdict = "clear" if v < 1e-4 and seat_test > 0.02 and blocked < 1e-4 else "inspect"
    return dict(
        plate=k,
        reference=name,
        device_intersection_mm3=round(v, 6),
        probe_diameter_mm=d,
        probe_depth_mm=depth,
        probe_intersection_mm3=round(blocked, 6),
        overtravel_intersection_mm3=round(seat_test, 4),
        result=verdict,
    )


def main():
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(examine, [(folder, c) for c in CASES]))
    for row in rows:
        print(
            row["reference"],
            row["result"],
            row["device_intersection_mm3"],
            row["probe_intersection_mm3"],
            row["overtravel_intersection_mm3"],
        )
    with (ROOT / "references.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    assert all(r["result"] == "clear" for r in rows)


if __name__ == "__main__":
    main()
