"""Bench gauges derived from published interfaces. These are not original hand solids."""

from oem_check import *


def evaluate(k):
    s = family(k)
    z = plane_z(s)
    part = offset(plate_for(k), z=-z)
    if k == "T48B":
        # Revo 1, Fig 4. Index the screws from the 50 -> 48 mm shoulder.
        g = fuse(cyl(25, -2, 0), cyl(24, -0.1, 23.1))
        for theta in s["angles"]:
            g = cut(g, rot(xcyl(1.25, 20.0, 24.2, 0, 8.5), theta))
        probes = [rot(xcyl(1.19, 21.65, 23.8, 0, 8.5), theta) for theta in s["angles"]]
    elif k == "T38I":
        g = cut(cyl(26, -8.1, 0), cyl(19.0, -8.2, 0.15))
        for theta in s["angles"]:
            g = cut(g, rot(xcyl(1.75, 18.8, 26.1, 0, -5), theta))
        probes = [rot(xcyl(1.5, 19, 26.2, 0, -5), theta) for theta in s["angles"]]
    else:
        raise KeyError(k)
    hits = [intersect(part, offset(g, z=d)) for d in (-0.005, 0.05)]
    return dict(
        plate=k,
        scope="drawing gauge",
        overlap_mm3=round(hits[0], 6),
        overtravel_mm3=round(hits[1], 6),
        blocked_mm3=round(intersect(compound(probes), g), 6),
    )


def compare(folder, k, n):
    # Compare a replacement male land to the male land on a supplier adapter.
    # Positive volume outside the metal boundary is measured with bolt holes plugged.
    if k == "T38O":
        o, u, depth, diam, station = ([21, 0, 0], [1, 0, 0], 9.8, 38, 6)
    else:
        o, u, depth, diam, station = ([0, 0, 6], [0, 0, 1], 8, 38, 5)
    dg, b = getbody(folder, n)
    src = orient(b, dict(normal=u, roll=0, centre=o))
    s = family(k)
    dst = offset(plate_for(k), z=-plane_z(s))
    ref = common(src, cyl(25, -depth - 0.05, -0.001))
    # Restrict the comparison to the pilot shell and exclude the lead-in chamfers.
    slab = cyl(21, -depth + 1.1, -0.15)
    new = common(dst, slab)
    old = common(ref, slab)
    p = [
        rot(
            xcyl(
                s["bore"] / 2 - 0.05, 14.45 if k == "T38I" else 13.25, 20.0, 0, -station
            ),
            a,
        )
        for a in s["angles"]
    ]
    return dict(
        plate=k,
        scope="male adapter overlay",
        reference=n,
        sha256=dg,
        section_mm=[round(-depth + 1.1, 2), -0.15],
        outside_reference_mm3=round(volume(cut(new, old)), 6),
        shared_mm3=round(intersect(new, old), 6),
        blocked_reference_mm3=round(intersect(compound(p), ref), 6),
        blocked_plate_mm3=round(intersect(compound(p), dst), 6),
    )


def run(folder):
    results = [evaluate(k) for k in ["T48B", "T38I"]]
    for k, n in [("T38I", "rm_787.step"), ("T38O", "omni1_0.step")]:
        results.append(compare(folder, k, n))
    for row in results:
        assert all(
            row[k] < 1.0e-4
            for k in row
            if k
            in (
                "outside_reference_mm3",
                "blocked_reference_mm3",
                "blocked_plate_mm3",
                "blocked_mm3",
                "overlap_mm3",
            )
        ), row
        assert (
            row.get("overtravel_mm3", 1) > 0.02 and row.get("shared_mm3", 1) > 0.02
        ), row
    print(json.dumps(results, indent=1))
    (RES / "profile_checks.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
