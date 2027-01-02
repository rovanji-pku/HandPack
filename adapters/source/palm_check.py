"""Bare Ruiyan wrist checks against the original installed palm and terminal.

All dimensions in mm. The axial and lateral insertion trials precede screw
installation. The full solid check at the seat also runs in oem_check.py.
"""

from concurrent.futures import ProcessPoolExecutor
import sys, json
from pathlib import Path
from oem_check import getbody, orient, selected, intersect, plate_for
from library import ROOT, RES, family, plane_z, positions
from handpack.kernel import box, check, common, offset, cyl, compound, xy, volume, rot
from manual.verify import load as classic
from manual.parts import height
from direct.verify import load as rounded
from direct.parts import BY_ID, ANGLES, place, xcyl, GRIP, HEAD_H

GAPS = [8, 5, 3.8, 3.25, 2, 1.25, 0.6, 0.25, 0.05, 0.005]
EPS = 0.0001


def at_face(tag, k):
    if tag == "C05":
        s = family(k)
        return offset(plate_for(k), z=-plane_z(s)), s["cage"], s["port"]
    key = "T24" if k == "T24D" else "T25"
    t = BY_ID[key]
    assert not t["clock"]
    if tag == "E66":
        from axial.verify import device_frame

        q = device_frame(key)
    else:
        q = classic(key) if tag == "S68" else rounded(key)
    return offset(q, z=height(t) + t["spigot"][1]), t["cage"], t["bore"]


def material(part, native, g, large):
    values = []
    a, b = g["radii"]
    for t in g["inner_angles"]:
        for member, r in [
            (part, (a + b) * 0.5),
            (native, 15.7 if large else 8.52),
            (part, g["outer_radius"] - 0.72),
        ]:
            probe = rot(box(r - 0.07, -0.07, -0.56, 0.14, 0.14, 0.14), t)
            values.append(intersect(member, probe) / volume(probe))
    return min(values)


def trial(folder, c, systems=("C05", "R66", "S68")):
    large = c["plate"] == "T24D"
    digest, data = getbody(folder, c["file"])
    assert digest == c["sha256"]
    full = orient(selected(data, c["solids"]), c)
    # The wrist slice completely covers the projecting guides and has extra
    # depth beyond their ends. Preserve all selected terminal components.
    local = check(
        common(full, box(-25, -25, -5.6, 50, 50, 10)), "terminal slice", False
    )
    thumb = orient(selected(data, [12]), c) if c["id"] == "full_ry-h2-w0611" else None
    rows = []
    for tag in systems:
        k = c["plate"]
        part, g, bore = at_face(tag, k)
        key = k if tag == "C05" else ("T24" if large else "T25")
        ins = [intersect(part, offset(local, z=-gap)) for gap in GAPS]
        past = intersect(part, offset(local, z=0.05))
        stock = material(part, local, g, large)

        # Detect what moves freely and what is physically stopped with
        # the wrist nearly seated. Do not infer screw alignment at an offset.
        def lateral(d, a):
            x, y = xy(d, a)
            return intersect(part, offset(local, x, y, -0.005))

        low = [lateral(0.08, a) for a in (0, 90, 180, 270)]
        high = [lateral(0.95, a) for a in (0, 90, 180, 270)]
        d = 1.95 if large else 1.50
        entry = (3.0 if large else 2.50) if tag == "C05" else (3.60 if large else 2.1)
        through = compound(
            cyl(d * 0.5, -entry, 0.25, x, y) for x, y in positions(family(k))
        )
        screw = intersect(through, local) + intersect(through, part)
        # H6 includes the 3.3 mm proud terminal in the OEM selection.
        start = 0 if large else (3.65 if tag == "C05" else 3.9)
        exit_gauge = cyl(bore / 2 - 0.04, start + 0.01, 14)
        cable = intersect(part, exit_gauge) + intersect(local, exit_gauge)
        distant = None
        if thumb is not None:
            distant = intersect(part, thumb)
            if tag == "R66":
                access = compound(
                    place(xcyl(1.70, GRIP + HEAD_H, 72), a) for a in ANGLES
                )
                distant += intersect(offset(access, z=11.4), thumb)
        assert max(ins + low + [screw, cable, distant or 0]) < EPS, (
            c["id"],
            tag,
            ins,
            low,
            screw,
            cable,
            distant,
        )
        assert past > 0.1 and min(high) > 0.005 and stock > 0.98, (
            c["id"],
            tag,
            high,
            past,
            stock,
        )
        rows.append(
            dict(
                system=tag,
                plate=key,
                reference=c["id"],
                axes=6,
                trial_entry_mm=entry,
                material_fraction_min=round(stock, 5),
                axial_worst_mm3=round(max(ins), 6),
                stop_mm3=round(past, 5),
                lateral_small_worst_mm3=round(max(low), 6),
                lateral_block_min_mm3=round(min(high), 5),
                lead_interference_mm3=round(cable, 6),
                screw_interference_mm3=round(screw, 6),
                adjacent_solid_mm3=None if distant is None else round(distant, 6),
            )
        )
        print(tag, key, c["id"], "clear", flush=True)
    return rows


def main():
    folder = Path(sys.argv[1])
    db = json.loads((ROOT / "catalog/registrations.json").read_text(encoding="utf8"))
    cases = [v for v in db if v["plate"] in ("T24D", "T20D")]
    with ProcessPoolExecutor(3) as pool:
        jobs = [pool.submit(trial, folder, c) for c in cases]
        rows = [r for job in jobs for r in job.result()]
    assert len(rows) == 9
    (RES / "palm_guides.json").write_text(
        json.dumps(
            dict(
                gaps_mm=GAPS,
                lateral_test_mm=[0.08, 0.95],
                lateral_directions_deg=[0, 90, 180, 270],
                results=rows,
            ),
            indent=2,
        )
        + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(
        len(rows),
        "bare wrist installations and",
        len(rows) * len(GAPS),
        "approach samples",
    )


if __name__ == "__main__":
    main()
