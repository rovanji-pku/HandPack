"""Retained 230100169901 assembly. Inspect exported STEP and permissible access."""

from pathlib import Path
import sys, json
from access import o12_gauges, skirt_gauge
from library import ROOT, RES, family, plane_z, PR, P_RING
from oem_check import getbody, orient, intersect, plate_for
from manual import parts
from manual.verify import load as classic
from direct.verify import load as rounded
from direct.parts import BY_ID
from handpack.kernel import cyl, rot, offset, xy, box, cut, compound, volume, check

EPS = 1e-4
GAPS = [12, 8, 6.6, 6, 4, 2, 1, 0.2, 0.05, 0.005]


def check_system(tag, stock):
    m = BY_ID["T09"]
    extra = m["spigot"][1]
    printed = tag != "C05"
    if printed:
        depth = parts.height(m) + extra
        yaw = m["clock"] if tag == "R66" else 0
        if tag == "E66":
            from axial.verify import device_frame

            plate = device_frame("T09")
        else:
            plate = (rounded if tag == "R66" else classic)("T09")
        p = rot(offset(plate, z=depth), -yaw)
    else:
        depth = family("T50O")["plate"] + family("T50O")["skirt"]
        p = offset(plate_for("T50O"), z=-plane_z(family("T50O")))
    steps = [intersect(p, offset(stock, z=-g)) for g in GAPS]
    stop = intersect(p, offset(stock, z=0.05))
    assert max(steps) < EPS and stop > 0.05, (tag, steps, stop)
    # Probe along the eight sectors, away from the rear screw windows.
    witness = []
    for a in range(0, 360, 45):
        for r, b in [(31.05, p), (33.1, stock), (35.7, p)]:
            x, y = xy(r, a)
            q = box(x - 0.08, y - 0.08, 2.85, 0.16, 0.16, 0.3)
            witness.append(intersect(q, b) / volume(q))
    assert min(witness) > 0.98, (tag, witness)
    paths = []
    seats = []
    for (fast, bit, head), (x, y) in zip(
        o12_gauges(printed), [xy(25, t) for t in (45, 135, 225, 315)], strict=True
    ):
        for q in (fast, bit, head):
            paths.extend((intersect(p, q), intersect(stock, q)))
        seats.append(intersect(stock, offset(head, z=0.05)))
        if printed:
            # A full nut must sit against the back of its pocket and let the
            # end of the screw pass without entering the arm-side plate.
            v = depth - m["nut_setback"] - 5
            nut = cut(parts.hexagon(10, v, v + 5), cyl(3, v - 0.10, v + 5.1))
            nut = offset(rot(nut, m["nut_clock"] if tag == "R66" else 0), x, y)
            paths.extend([intersect(p, nut), intersect(fast, nut)])
            seats.append(intersect(p, offset(nut, z=-0.05)))
            assert 14.3 > v + 5 and 14.3 < depth
    if not printed:
        for a in PR:
            probe = cyl(3.25, -22, extra - 0.10, *xy(P_RING, a))
            paths.append(intersect(p, probe))
    assert max(paths) < EPS and min(seats) > 0.1, (tag, paths, seats)
    return dict(
        plate="T09" if printed else "T50O",
        system=tag,
        overtravel_mm3=round(stop, 5),
        insertion_max_mm3=round(max(steps), 7),
        material_fraction_min=round(min(witness), 5),
        axial_paths=4,
        screw_length_mm=25 if printed else 20,
        max_blocked_mm3=round(max(paths), 7),
        positive_seat_mm3=round(min(seats), 4),
        rear_access=0 if printed else 8,
        screw_end_to_joint_mm=round(depth - (14.30 if printed else 9.30), 3),
    )


def main():
    c = next(
        u
        for u in json.loads(
            (ROOT / "catalog/registrations.json").read_text(encoding="utf8")
        )
        if u["id"] == "omni1_0_nested"
    )
    digest, q = getbody(Path(sys.argv[1]), c["file"])
    assert digest == c["sha256"]
    stock = orient(q, c)
    result = []
    for tag in ("C05", "R66", "S68"):
        r = check_system(tag, stock)
        result.append(r)
        print(tag, r, flush=True)
    (RES / "o12_skirt.json").write_text(
        json.dumps(dict(gaps_mm=GAPS, results=result), indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
