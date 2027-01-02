"""OmniHand Pro 2025. Check the wrist plus nearby shells and terminals.
The stock shoulder is hidden behind a lip and the assembled outer shells.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json, sys
from oem_check import getbody, orient, selected, intersect, plate_for
from library import ROOT, RES, plane_z, family
from handpack.kernel import cyl, xcyl, offset, rot, rev, compound, check, turn, cut
from manual.verify import load as classic
from manual.parts import height, hexagon, EARS
from direct.verify import load as rounded
from direct.parts import BY_ID
from direct.references import radial_access

PARTS = {"Pro_Right": [0, 31, 35, 36, 37, 38], "Pro_Left": [34, 35, 39, 30, 31, 32]}
EPS = 1e-4
GAPS = [10, 7, 4, 2, 1, 0.20, 0.005]


def sample(job, systems=("C05", "R66", "S68")):
    folder, c = job
    name = c["id"]
    digest, s = getbody(folder, c["file"])
    assert digest == c["sha256"]
    ids = PARTS[name]
    assert ids[0] == c["solids"][0]
    parts = [orient(selected(s, [i]), c) for i in ids]
    p = BY_ID["T23"]
    angles = p["drive"]["angles"]
    # The countersink starts at approximately R22. Use a 0.05 approach
    # margin and verify that the head is stopped after a short overtravel.
    stock = parts[0]
    heads = compound([rot(xcyl(3.50, 22.05, 65, 0, -5), a) for a in angles])
    body_side = compound([rot(xcyl(2, 14.05, 22.05, 0, -5), a) for a in angles])
    head_stop = min(
        intersect(rot(xcyl(3.50, 21.97, 22.05, 0, -5), a), stock) for a in angles
    )
    path = max(intersect(q, x) for q in parts for x in [heads, body_side])
    assert head_stop > 0.1 and path < EPS, (name, head_stop, path)
    # Negative control. Even with the 1 mm front lip cleared, a sleeve
    # approaching the Ø52 land would intersect the original outer pieces.
    ring = rev([(26.15, -1.2), (29, -1.2), (29, -4.6), (26.15, -4.6)])
    obstruction = sum(intersect(ring, q) for q in parts[-3:])
    lip = intersect(
        rev([(26.15, -0.1), (29, -0.1), (29, -0.95), (26.15, -0.95)]), stock
    )
    assert obstruction > 1 and lip > 1, (name, obstruction, lip)
    rows = []
    for tag in systems:
        if tag == "C05":
            a = offset(plate_for("T38P"), z=-plane_z(family("T38P")))
            screw = compound([rot(xcyl(1.60, 14.05, 19.2, 0, -5), t) for t in angles])
            paths = [heads, screw]
        else:
            if tag == "E66":
                from axial.verify import device_frame

                plate = device_frame("T23")
            else:
                plate = (classic if tag == "S68" else rounded)("T23")
            a = offset(plate, z=height(p))
            nm = cut(hexagon(7.0, 14.2, 17.4), cyl(2.0, 14, 18))
            nuts = compound(
                [rot(offset(turn(nm, (0, 1, 0), 90), z=-5), t) for t in angles]
            )
            paths = [heads, body_side, nuts]
        blocked = max(intersect(q, a) for q in paths)
        if tag == "R66":
            bit = offset(compound(radial_access()), z=height(p))
            blocked = max(blocked, max(intersect(bit, x) for x in parts))
        if tag == "S68":
            bit = compound(cyl(4.5, -35.2, 0.01, x, y) for x, y in EARS)
            blocked = max(blocked, max(intersect(bit, x) for x in parts))
        vals = [intersect(a, offset(q, z=-g)) for g in GAPS for q in parts]
        stop = intersect(a, offset(stock, z=0.05))
        assert max(vals + [blocked]) < EPS and stop > 0.05, (
            name,
            tag,
            max(vals),
            blocked,
            stop,
        )
        rows.append(
            dict(
                hand=name,
                system=tag,
                plate="T38P" if tag == "C05" else "T23",
                solid_indices=ids,
                approach_max_mm3=round(max(vals), 6),
                overtravel_mm3=round(stop, 4),
                tool_path_mm3=round(max(path, blocked), 6),
                head_stop_min_mm3=round(head_stop, 5),
                lip_control_mm3=round(lip, 4),
                shell_control_sum_mm3=round(obstruction, 4),
            )
        )
        print(name, tag, "clear", flush=True)
    return rows


def main():
    rules = json.loads((ROOT / "catalog/registrations.json").read_text(encoding="utf8"))
    with ProcessPoolExecutor(2) as pool:
        tasks = [(Path(sys.argv[1]), c) for c in rules if c["id"] in PARTS]
        rows = [r for batch in pool.map(sample, tasks) for r in batch]
    assert len(rows) == 6
    (RES / "pro_wrist.json").write_text(
        json.dumps(dict(gaps_mm=GAPS, results=rows), indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print("Six installed wrist checks passed")


if __name__ == "__main__":
    main()
