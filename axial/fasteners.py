"""Check device-side hardware gauges against the actual four E66 stations.

Work in one local device frame at a time. For unknown native screw lengths
only the portion inside the plate and its nominal shoulder are exercised.
"""

from concurrent.futures import ProcessPoolExecutor
import csv
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from .parts import ROOT, BY_ID, native, rot, turn, cyl, xcyl, compound, offset, hardware
from .verify import EPS, load, overlap

HEAD_RADIUS = {2: 1.9, 2.5: 2.25, 3: 2.75, 4: 3.50, 6: 5, 8: 6.5}


def gauges(p):
    d = p["m"]
    t = p["height"]
    if p["mode"] == "gauge":
        return
    r = HEAD_RADIUS[d]
    if "drive" in p or p["mode"] == "radial":
        spec = p.get("drive")
        if spec is None:
            spec = dict(
                z=p["sleeve"] - 4.10,
                angles=[45, 135, 225, 315],
                seat=[24.6],
                begin=16.6,
            )
        z = t + spec["z"]
        if "pocket" in spec:
            af, h = native.NUT[d]
            stop = spec["pocket"][1]
            local = offset(turn(native.hexagon(af, stop - h, stop), (0, 1, 0), 90), z=z)
            # The screw is outside-in through the native shoulder. Only
            # the shank beyond the nut is added, so no volumes double count.
            band = [local, xcyl(d / 2, stop, 22.05 if d == 4 else 17, 0, z)]
            if d == 4:
                band.append(xcyl(r, 22.05, 22.05 + d, 0, z))
        else:
            stop = spec["seat"][0]
            band = [
                xcyl(d / 2, spec["begin"], stop, 0, z),
                xcyl(r, stop, stop + d, 0, z),
            ]
        for a in spec["angles"]:
            yield compound(rot(part, a) for part in band)
        return
    end = t + p.get("spigot", [0, 0])[1]
    if p["mode"] == "socket":
        s = d + 0.5
        seat = cyl(r, s - d, s)
    else:
        af, h = native.NUT[d]
        s = native.nut_gap(p) + h
        seat = rot(native.hexagon(af, s - h, s), p["nut_clock"])
    assert end > s
    for x, y in native.positions(p):
        yield offset(compound([seat, cyl(d / 2, s, end)]), x, y)


def trial(k):
    p = BY_ID[k]

    def mount(q):
        a = rot(q, p["clock"])
        return a if p["side"] == "arm" else native.mirror_z(a)

    native_set = [mount(q) for q in gauges(p)]
    row = dict(
        plate=k,
        hardware=p["mode"],
        axes=len(native_set),
        native_to_plate_mm3="",
        native_to_common_mm3="",
        minimum_hardware_gap_mm="",
    )
    if native_set:
        group = compound(native_set)
        shared = compound(hardware().values())
        plate_hit = overlap(group, load(k))
        hardware_hit = overlap(group, shared)
        dist = BRepExtrema_DistShapeShape(group, shared)
        assert dist.IsDone()
        margin = dist.Value()
        assert max(plate_hit, hardware_hit) < EPS and margin > 0.01, (
            k,
            plate_hit,
            hardware_hit,
            margin,
        )
        row.update(
            native_to_plate_mm3=round(plate_hit, 7),
            native_to_common_mm3=round(hardware_hit, 7),
            minimum_hardware_gap_mm=round(margin, 5),
        )
    print(k, len(native_set), row["minimum_hardware_gap_mm"], flush=True)
    return row


def main():
    assert __debug__
    with ProcessPoolExecutor(3) as pool:
        checks = list(pool.map(trial, BY_ID))
    with (ROOT / "fasteners.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(checks[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(checks)
    print(len(checks), "plates", sum(r["axes"] for r in checks), "hardware gauges")


if __name__ == "__main__":
    main()
