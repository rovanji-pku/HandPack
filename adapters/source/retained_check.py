"""Physical-section and installation checks for Ruiyan's five-millimetre rings.

Read the full assemblies and isolated rings outside the repository. Test the
distributed CAD for all three interfaces at the native datum. No threads,
wire bends, connector latches or material deformation are simulated.
"""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json, sys
from oem_check import getbody, orient, selected, intersect, plate_for
from library import ROOT, RES, family, plane_z
from handpack.kernel import offset, rot, box, zone, compound, cyl, xcyl
from manual.parts import height
from manual.verify import load as classic
from direct.verify import load as rounded
from direct.parts import BY_ID

GAPS = (8.0, 5.0, 3.8, 2.4, 1.6, 0.8, 0.2, 0.05, 0.005)
EPS = 1e-4
MAP = {"T24": "T12", "T20": "T13"}
ROTATIONS = (60, 120, 180, 240, 300)


def native_plate(system, key):
    if system == "C05":
        s = family(key)
        return key, offset(plate_for(key), z=-plane_z(s)), s["liners"], s["angles"]
    k = MAP[key]
    p = BY_ID[k]
    assert p["clock"] == 0
    if system == "E66":
        from axial.verify import device_frame

        a = device_frame(k)
    else:
        a = rounded(k) if system == "R66" else classic(k)
    return k, offset(a, z=height(p) + p["spigot"][1]), p["liners"], p["drive"]["angles"]


def triplets(part, ring, key, liners):
    """Each tiny gauge must sit fully in its own member of the nested seat."""
    large = key == "T24"
    wall = 9 if large else 7
    radius = 15 if large else 12.5
    theta = liners["angle"]
    ins = (liners["inside"] + liners["outside"]) / 2
    results = []

    def test(s, x, y):
        p = rot(box(x - 0.08, y - 0.08, -0.66, 0.16, 0.16, 0.16), theta)
        return intersect(s, p) / (0.16**3)

    for sign in (-1, 1):
        # Offset the probes away from retained axial fasteners.
        x = sign * 1.45
        results += [
            test(part, x, sign * ins),
            test(ring, x, sign * (wall + 0.22)),
            test(part, x, sign * (radius + 0.85)),
        ]
    results += [test(part, 8.7, 0), test(ring, 10.05, 0), test(part, radius + 0.85, 0)]
    assert min(results) > 0.985, (key, results)
    return round(min(results), 5)


def checked(folder, c):
    digest, s = getbody(folder, c["file"])
    assert digest == c["sha256"], c["file"]
    return orient(selected(s, c["solids"]), c)


def run_case(job, systems=("C05", "R66", "S68")):
    folder, c, isolated = job
    body = checked(folder, c)
    ring = checked(folder, isolated)
    key = c["plate"]
    large = key == "T24"
    result = []
    for system in systems:
        k, p, liners, angles = native_plate(system, key)
        mm = [intersect(p, offset(body, z=-d)) for d in GAPS]
        single = intersect(p, offset(ring, z=-0.005))
        stop = intersect(p, offset(body, z=0.05))
        # A wrong clocking still aligns all six side holes. The three pads
        # must reject it before the flat seating face can make contact.
        wrong = [intersect(p, rot(offset(ring, z=-0.005), a)) for a in ROTATIONS]
        w, h = liners["opening"]
        zmin = -4.25 if large else -1.5
        lead = zone(0, 0, w - 0.4, h - 0.4, zmin, 12.1, 0.38)
        through = intersect(lead, p) + intersect(lead, body)
        rad = 15 if large else 12.5
        heads = compound(
            [rot(xcyl(2.25, rad + 4.15, rad + 6.65, 0, -2.2), a) for a in angles]
        )
        bits = compound([rot(xcyl(1.55, rad + 6.65, 53, 0, -2.2), a) for a in angles])
        threads = compound(
            [rot(xcyl(0.97, rad - 1.85, rad + 0.15, 0, -2.2), a) for a in angles]
        )
        shanks = compound(
            [rot(xcyl(1.25, rad, rad + 4.15, 0, -2.2), a) for a in angles]
        )
        paths = max(
            [intersect(threads, body), intersect(shanks, p)]
            + [intersect(x, v) for x in (heads, bits) for v in (p, body)]
        )
        seat = intersect(p, rot(xcyl(2.25, rad + 4.10, rad + 4.15, 0, -2.2), angles[0]))
        assert (
            max(mm + [single, through, paths]) < EPS
            and stop > 0.02
            and min(wrong) > 0.5
            and seat > 0.04
        ), (system, c["id"], mm, single, stop, wrong, through, paths, seat)
        result.append(
            dict(
                system=system,
                plate=k,
                reference=c["id"],
                isolated=isolated["id"],
                worst_approach_mm3=round(max(mm + [single]), 6),
                stop_mm3=round(stop, 4),
                wrong_clock_mm3=[round(v, 4) for v in wrong],
                axes=len(angles),
                screw_path_mm3=round(paths, 6),
                screw_seat_mm3=round(seat, 5),
                lead_gauge_mm=[round(w - 0.4, 3), round(h - 0.4, 3), -zmin],
                lead_intersection_mm3=round(through, 6),
                material_fraction_min=triplets(p, ring, key, liners),
            )
        )
        print(c["id"], system, k, "clear", flush=True)
    return result


def main():
    directory = Path(sys.argv[1])
    db = {
        c["id"]: c
        for c in json.loads(
            (ROOT / "catalog/registrations.json").read_text(encoding="utf8")
        )
    }
    jobs = [
        (directory, db["full_" + x + "-ring"], db[x + "_2"])
        for x in ["ry-h2-a1", "ry-h2-w0611", "ry-h6"]
    ]
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = [v for sub in pool.map(run_case, jobs) for v in sub]
    assert len(rows) == 9
    (RES / "retained_rings.json").write_text(
        json.dumps(
            dict(gaps_mm=GAPS, wrong_clock_deg=ROTATIONS, results=rows), indent=2
        )
        + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(
        len(rows),
        "retained ring installations,",
        len(rows) * len(GAPS),
        "approach samples",
    )


if __name__ == "__main__":
    main()
