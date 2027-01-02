"""Probe the E66 guide lands and OEM material across thin Ruiyan walls.

Run with the same external parts, hands and mesh directories as axial.references.
"""

import argparse, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from .parts import ROOT, BY_ID, box, xy, cyl, compound, rot, xcyl, offset, native
from .verify import load, overlap, EPS
from .references import jobs, placed
from manual.wrist_fit import PROBES

# Probe radii are ordered from pilot to device wall to outside guard.
# Choose planes through the webs. Skip screw axes, the cable exit on T21
# and open sectors between the three lobes on T22.
ROUND = tuple(range(0, 360, 45))
LOCATIONS = {
    "T11": ((8.0, 16.1, 18.1), ROUND, (0.80, 1.5)),
    "T14": ((8.0, 22.9, 25.1), ROUND, (0.80, 2.35)),
    "T20": ((8.5, 17.0, 19.1), ROUND, (0.80, 1.5)),
    "T21": ((13.6, 16.0, 18.1), (0, 45, 135, 180, 225, 240, 300, 315), (0.80, 3.0)),
    "T22": ((10.5, 14.9, 17.1), (0, 25, 95, 120, 145, 215, 240, 265, 335), (0.80, 4.6)),
}
GAPS = (9, 6, 4, 2, 1, 0.4, 0.1, 0.005)


def check(job):
    ref, k, sign, wrist = placed(job)
    plate = load(k)
    spec = BY_ID[k]
    assert sign == -1 and spec["clock"] == 0 and spec["height"] == 10
    radii, angles, depths = LOCATIONS[k]
    clearance = max(overlap(plate, offset(wrist, z=-d)) for d in GAPS)
    stop = overlap(plate, offset(wrist, z=0.05))
    assert clearance < EPS and stop > 0.02, (ref, clearance, stop)
    fractions = []
    for depth in depths:
        for theta in angles:
            for radius, member in zip(radii, (plate, wrist, plate)):
                x, y = xy(radius, theta)
                q = box(x - 0.075, y - 0.075, -10 - depth - 0.075, 0.15, 0.15, 0.15)
                filled = overlap(q, member) / 0.15**3
                assert 0.98 < filled < 1.01, (ref, k, depth, theta, radius, filled)
                fractions.append(filled)
    if k in PROBES:
        d, start, end = PROBES[k]
        axes = spec["drive"]["angles"]
        z = -10 - spec["drive"]["z"]
        gauges = compound(rot(xcyl(d / 2, start, end, 0, z), a) for a in axes)
    else:
        d = spec["m"]
        axes = native.positions(spec)
        gauges = compound(cyl(d / 2, -11.4, -9.99, x, y) for x, y in axes)
    path = overlap(gauges, wrist)
    assert path < EPS, (k, ref, path)
    print(k, ref, len(fractions), "probes", flush=True)
    return dict(
        plate=k,
        reference=ref,
        approach_mm3=round(clearance, 6),
        stop_mm3=round(stop, 5),
        depths_mm=depths,
        radii_mm=radii,
        angles_deg=angles,
        count=len(fractions),
        min_fraction=round(min(fractions), 5),
        axes=len(axes),
        bore_gauge_mm=d,
        bore_intersection_mm3=round(path, 6),
    )


def main():
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["parts", "hands", "surfaces"]:
        parser.add_argument(name, type=Path)
    parser.add_argument("--tool-cache", type=Path)
    args = parser.parse_args()
    args.only = list(LOCATIONS)
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(check, jobs(args)))
    assert len(rows) == 10
    record = dict(gaps_mm=GAPS, box_edge_mm=0.15, results=rows)
    (ROOT / "rings.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(len(rows), "installations", sum(r["count"] for r in rows), "material samples")


if __name__ == "__main__":
    main()
