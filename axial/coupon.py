"""One E66 ear in the assembly frame. Dimensions in millimetres."""

import json, math
import numpy as np
from handpack.kernel import sector, common, pair_check, volume
from .build import *
from .verify import overlap, EPS
from .driver import STAGE, THREAD

OUT = ROOT / "fit"


def piece(arm=False, control=False):
    p = dict(
        id="sample",
        diameter=66.0,
        side="arm" if arm else "tool",
        mode="gauge",
        m=3,
        bore=12,
        height=11 if arm else 10,
        clock=0,
        pattern=[0, 0, 0],
    )
    theta = ANGLES[1] if control else ANGLES[0]
    raw = plate(p)
    clip = sector(19, 42, -14, 14, theta, 18)
    return check(clean(offset(rot(common(raw, clip), -theta), x=-R)), "station")


def export(name, q, arm):
    path = OUT / (name + ".step")
    write_step(path, [q])
    label_step(path, [name])
    back = check(readstep(path))
    assert abs(precise(back) - precise(q)) < 0.001
    bed = offset(turn(back, (1, 0, 0), 180), z=11 if arm else 0)
    stl(path.with_suffix(".stl"), bed)
    m = tm.load(path.with_suffix(".stl"), force="mesh", process=True)
    assert m.is_volume and m.body_count == 1 and abs(m.bounds[0, 2]) < 0.001
    assert abs(m.volume / precise(back) - 1) < 0.002
    return back, dict(
        name=name,
        volume_cc=round(precise(back) / 1000, 3),
        size_mm=np.round(m.extents, 3).tolist(),
    )


def trial(a, b, ctrl):
    parts = {"Long pilot": a, "Deep seat": b, "M3 x 16": screw(), "Hex nut": nut()}
    path = OUT / "E66_sample.step"
    write_step(path, list(parts.values()))
    label_step(path, list(parts))
    q = check(readstep(path), "fit assembly", False)
    assert solids(q) == 4
    assert not pair_check(parts, eps=EPS)["overlap"]
    stops = overlap(a, offset(b, z=0.05))
    wrong = overlap(a, ctrl)
    assert stops > 1 and wrong > 0.2
    entry = [overlap(a, offset(b, z=-h)) for h in (6, 4, 2.5, 2, 1, 0.50, 0.20, 0.005)]
    assert max(entry) < EPS
    # Check lateral fit with no screw installed. The marked pilot uses a
    # circular pocket. Short pilots have radial relief on the full plate.
    shifts = []
    for theta in range(0, 360, 45):

        def test(d):
            return overlap(a, offset(b, *xy(d, theta), z=-0.005))

        free, hit = test(0.15), test(0.25)
        assert free < EPS and hit > 0.01, (theta, free, hit)
        shifts.append(dict(deg=theta, at_015=round(free, 7), at_025=round(hit, 5)))
    return dict(
        overtravel_mm3=round(stops, 4),
        wrong_pocket_mm3=round(wrong, 4),
        axial_max_mm3=round(max(entry), 7),
        offsets_mm3=shifts,
        pilot_tip_clearance_mm=END_GAP,
        short_pocket_stand_off_mm=round(LONG - SHORT - END_GAP, 3),
        nut_clearance_across_flats_mm=round(NUT_POCKET - NUT_AF, 3),
        tip_preload_z_mm=round(HEAD_PLANE + LENGTH - STAGE, 3),
        thread_travel_mm=round(THREAD, 3),
    )


def main():
    OUT.mkdir(exist_ok=True)
    a, x = export("E66_pilot", piece(True), True)
    b, y = export("E66_receiver", piece(), False)
    c, z = export("E66_short_control", piece(False, True), False)
    result = dict(parts=[x, y, z], **trial(a, b, c))
    (OUT / "checks.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print("Matching sample pair", round(x["volume_cc"] + y["volume_cc"], 3), "cm³")


if __name__ == "__main__":
    main()
