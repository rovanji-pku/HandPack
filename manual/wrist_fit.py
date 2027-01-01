"""Check a bare wrist from each full public hand assembly. No OEM solids are distributed."""

from pathlib import Path
import argparse, csv
from handpack.kernel import (
    readstep,
    offset,
    rot,
    turn,
    xcyl,
    compound,
    TopExp_Explorer,
    TopAbs_SOLID,
)
from .parts import ROOT, mirror_z, height
from .build import BY_ID
from .verify import load, overlap

# Cache stem, plate, zero-based STEP solid, native datum, rotation to positive
# axial depth (degrees, X or Y), in-plane clocking after the frame change.
CASES = [
    ("ry-h1-16", "T22", 368, (0, 0, 4.5), 0, 0),
    ("ry-h1-16-a2", "T21", 78, (0, 3, 0), 90, 0),
    ("ry-h2", "T21", 141, (100.815, -42.122, 1003.482), 90, 0),
    ("ry-h5", "T21", 4, (21.216, -46.368, 16.391), 90, 0),
    ("ry-h7", "T21", 62, (-57.222, -52.552, 1000.291), 90, -0.128),
    ("Pro_Right", "T23", 0, (-280.339, 18.098, -137.422), 0, 0),
    ("Pro_Left", "T23", 34, (-280.339, 18.098, 137.422), 180, 0),
]
# Diameter and start/end radii of a smooth cylinder in the factory hole.
PROBES = {"T21": (3.0, 14.5, 20.0), "T22": (2.34, 12.8, 18.0), "T23": (4.0, 18.0, 22.0)}


def get_wrist(folder, case, cached):
    name, k, i, origin, angle, clock = case
    if cached:
        return readstep(
            folder / (name + ("_wrist" if k == "T23" else f"_{i}") + ".stp")
        )
    src = readstep(folder / (name + ".step"))
    tr = TopExp_Explorer(src, TopAbs_SOLID)
    for _ in range(i):
        tr.Next()
    s = offset(tr.Current(), *[-x for x in origin])
    if angle:
        s = turn(s, (0, 1, 0) if angle == 180 else (1, 0, 0), angle)
    return s


def mounted_wrist(folder, case, cached):
    """Convert the cached positive-depth datum to the physical wrist frame.

    The cable window on T21 faces +Y. T23 follows the manufacturer's
    D flat and T22 keeps its physical +X direction. All moves are rigid.
    """
    return orient_wrist(get_wrist(folder, case, cached), case)


def orient_wrist(part, case):
    v = rot(part, case[-1])
    return turn(v, (1, 0, 0) if case[1] == "T22" else (0, 1, 0), 180)


def check_wrist(folder, case, cached):
    name, k, i, origin, angle, clock = case
    p = BY_ID[k]
    body = mirror_z(mounted_wrist(folder, case, cached))
    part = mirror_z(load(k))
    t = height(p)
    distances = (8, 5, 3, 1, 0.25, 0.005)
    intrusion = max(overlap(part, offset(body, z=t + d)) for d in distances)
    bearing = overlap(part, offset(body, z=t - 0.05))
    d, r1, r2 = PROBES[k]
    spec = p["drive"]
    gauges = compound(
        [rot(xcyl(d / 2, r1, r2, 0, spec["z"]), a) for a in spec["angles"]]
    )
    v = overlap(body, gauges)
    assert intrusion < 1e-4 and v < 1e-4 and bearing > 0.05, (
        name,
        intrusion,
        v,
        bearing,
    )
    print(name, k, "clear", flush=True)
    return [
        name,
        k,
        i,
        len(distances),
        round(intrusion, 6),
        len(spec["angles"]),
        d,
        round(v, 6),
        round(bearing, 4),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--cached", action="store_true", help="Use pre-aligned wrist components."
    )
    args = parser.parse_args()
    rows = [check_wrist(args.folder, c, args.cached) for c in CASES]
    with (ROOT / "bare-wrists.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "model",
                "plate",
                "solid_index",
                "axial_samples",
                "max_intersection_mm3",
                "radial_holes",
                "probe_diameter_mm",
                "probe_intersection_mm3",
                "overtravel_mm3",
            ]
        )
        w.writerows(rows)


if __name__ == "__main__":
    main()
