"""Optional check against local OEM STEP files. See references.csv for source filenames."""

from pathlib import Path
import sys, csv
from concurrent.futures import ProcessPoolExecutor
from handpack.kernel import (
    readstep,
    offset,
    rot,
    turn,
    cyl,
    compound,
    xcyl,
    TopExp_Explorer,
    TopAbs_SOLID,
)
from .parts import ROOT, positions, height, mirror_z
from .build import BY_ID
from .verify import load, overlap

# Local cache name, plate, mount origin in manufacturer coordinates, outward
# normal, clock angle, probe diameter, probe insertion from the device datum.
CASES = [
    ("dex0.step", "T02", (0, 0, 0), "Y-face", 90, 2.4, 4.0),
    ("ry-h1-16_2.step", "T20", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h1-16-a2_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h2_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    ("ry-h5_2.step", "T11", (0, 0, 0), "X", 0, 3, 3),
    # The six radial bores repeat. Locate the non-round opening as installed.
    ("ry-h2-a1_2.step", "T12", (0, 0, 5), "-Z", -90, 1.95, 2),
    ("ry-h2-w0611_2.step", "T12", (0, 0, 5), "-Z", -90, 1.95, 2),
    ("ry-h6_2.step", "T13", (0, 0, 5), "-Z", 0, 1.95, 2),
    ("ry-h7_1.step", "T14", (-2, 0, 0), "X", -14.833, 2, 14),
    ("omni1_0.step", "T09", (2.5, 0, 0), "X", 0, 6, 10.7),
    ("revo0_1.stp", "T05", (0, -5, 0), "Y", 90, 2.38, 2.25),
    ("revo1_1.stp", "T06", (0.0147, -3, -0.0147), "Y", 0, 2.38, 2.25),
    ("wuji_55.step", "T07", (0, 0, 0), "Z", 0, 6, 3.2),
    ("wuji_254.step", "T08", (52.408, -2.1322, -54.478), "Z", 0, 6, 1.8),
    ("wuji_437.step", "T08", (52.408, -2.1322, -54.478), "Z", 0, 6, 1.8),
    ("wuji_630.step", "T08", (52.408, -2.1322, -54.478), "Z", 0, 6, 1.8),
    ("ry-j1-0102-110_1.step", "T15", (0, 0, 0), "Y", 0, 2.3, 3.5),
    ("ry-j1-0102-90_0.step", "T16", (-66.0882, 3.6786, 953.0716), "Z", 0, 0, 0),
    ("ry-j1-0102-120_0.step", "T19", (-80.4254, -39.8387, 1000), "-Y", 0, 4, 10),
]


def align(s, origin, axis, clock):
    """Place unmodified vendor geometry in the assembled frame, hand at -Z."""
    s = offset(s, *[-v for v in origin])
    if axis == "X":
        s = turn(turn(s, (1, 1, 1), -120), (1, 0, 0), 180)
    elif axis in ("Y", "Y-face"):
        s = turn(s, (1, 0, 0), -90)
    elif axis == "-Y":
        s = turn(s, (1, 0, 0), 90)
    elif axis == "Z":
        s = turn(s, (1, 0, 0), 180)
    elif axis != "-Z":
        raise ValueError(axis)
    return rot(s, clock)


def examine(job):
    folder, case = job
    name, k, origin, axis, clock, d, depth = case
    p = BY_ID[k]
    part = mirror_z(load(k))
    seat = height(p) + p.get("spigot", [0, 0])[1] + p.get("sleeve", 0)
    src = readstep(folder / name)
    if k == "T02":
        from OCP.TopAbs import TopAbs_SHELL
        from OCP.ShapeFix import ShapeFix_Solid
        from OCP.TopoDS import TopoDS
        from handpack.kernel import check

        it = TopExp_Explorer(src, TopAbs_SHELL, TopAbs_SOLID)
        for _ in range(11):
            it.Next()
        shell = TopoDS.Shell_s(it.Current())
        assert shell.Closed()
        src = check(ShapeFix_Solid().SolidFromShell(shell))
    if k == "T19":
        # Only the rear mounting plate is present at this station in the source.
        src = TopExp_Explorer(src, TopAbs_SOLID).Current()
    # Apply the same depth convention to both the plate and its reference
    # when testing with the positive-depth probes below.
    body = mirror_z(align(src, origin, axis, clock))
    # A 5 micron offset separates coincident faces. A deliberate overtravel
    # tests that material really seats on the datum.
    v = overlap(part, offset(body, z=seat + 0.005))
    seat_test = overlap(part, offset(body, z=seat - 0.05))
    if k in ("T12", "T13"):
        radius = p["pattern"][0] / 2
        probes = compound(
            [
                rot(xcyl(d / 2, radius - depth, radius + 0.25, 0, 2.2), a)
                for a in p["drive"]["angles"]
            ]
        )
        for a in p["drive"]["angles"]:
            assert (
                overlap(
                    body,
                    rot(xcyl(d / 2 + 0.3, radius - depth, radius + 0.25, 0, 2.2), a),
                )
                > 1
            )
    elif p["mode"] == "radial":
        probes = compound(
            [
                rot(xcyl(d / 2, 19 - depth, 19.3, 0, -4.1), a)
                for a in [45, 135, 225, 315]
            ]
        )
    else:
        probes = compound([cyl(d / 2, -0.1, depth, x, y) for x, y in positions(p)])
    blocked = overlap(probes, body) if d else 0
    if k == "T02":
        for x, y, _, _ in p["pins"]:
            blocked += overlap(body, cyl(1.97, -0.1, 1.85, x, y))
            assert overlap(body, cyl(2.3, -0.1, 1.85, x, y)) > 0.3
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
