"""Compact single-station trial of the R66 long tongue, square nut and screw.

This is a supported fit sample. Keep the two coupons away from the robot.
"""

import math, json
import numpy as np
import trimesh as tm
from OCP.BRepCheck import BRepCheck_Analyzer
from .parts import (
    ROOT,
    ANGLES,
    plate,
    place,
    nut,
    button,
    FEED,
    nut_entry,
    GRIP,
    HEAD_H,
    LENGTH,
)
from .build import label_step, precise
from manual.verify import overlap
from handpack.kernel import (
    check,
    common,
    sector,
    clean,
    offset,
    turn,
    rot,
    xcyl,
    stl,
    readstep,
    write_step,
    pair_check,
    solids,
)

OUT = ROOT / "fit"
A = ANGLES[0]
EPS = 1e-4


def part(side, regular=False):
    # Include the same rolled 66 mm rim as a full plate, omitting OEM details.
    cfg = dict(
        id="sample-" + side,
        diameter=66,
        side=side,
        height=11 if side == "arm" else 10,
        mode="gauge",
        m=3,
        bore=12,
        clock=0,
        pattern=[0, 0, 0],
    )
    angular = ANGLES[1] if regular else A
    blank = plate(cfg)
    mask = sector(15, 37, -13, 13, angular, 23)
    return check(clean(rot(common(blank, mask), A - angular)), side)


def export(name, s, arm):
    path = OUT / (name + ".step")
    write_step(path, [s])
    label_step(path, [name])
    result = check(readstep(path), name)
    assert abs(precise(result) - precise(s)) < 0.001
    mounted = turn(rot(result, -A), (1, 0, 0), 180)
    on_bed = offset(mounted, x=-23.5, z=11 if arm else 0)
    f = path.with_suffix(".stl")
    stl(f, on_bed)
    m = tm.load(f, force="mesh", process=True)
    assert m.is_volume and m.body_count == 1 and abs(m.bounds[0, 2]) < 0.001
    assert abs(m.volume / precise(result) - 1) < 0.001
    return result, dict(
        name=name,
        solid_cc=round(precise(result) / 1000, 3),
        size_mm=np.round(m.extents, 3).tolist(),
    )


def trial(arm, tool, regular):
    n = place(nut(), A)
    pieces = {
        "Long tongue": arm,
        "Matching socket": tool,
        "Square nut": n,
        "M3 x 8 screw": place(button(), A),
    }
    assert not pair_check(pieces, eps=EPS)["overlap"]
    path = OUT / "R66_sample.step"
    write_step(path, list(pieces.values()))
    label_step(path, list(pieces))
    q = readstep(path)
    assert solids(q) == 4 and BRepCheck_Analyzer(q).IsValid()
    # The negative control has the same plan, screw axis and floor as a short pocket.
    assert overlap(arm, regular) > 0.1
    stop = overlap(arm, offset(tool, z=0.05))
    assert stop > 0.2
    phases = []
    for dz in (12, 9, 7, 5, 2, 1, 0.5, 0.1, 0.01, 0):
        shift = offset(tool, z=-dz)
        worst = max(overlap(shift, a) for a in (arm, n))
        assert worst < EPS, (dz, worst)
        phases.append((dz, round(worst, 7)))
    # From the free end first. A longer straight feed cannot clear the base.
    lift, slide = nut_entry(A)
    assert max(overlap(arm, x) for x in (lift, slide)) < EPS
    wrong_feed = overlap(arm, place(offset(nut(), x=-7), A))
    assert wrong_feed > 0.10
    for dist in (FEED, 3, 2, 1, 0.50, 0.10, 0):
        assert overlap(arm, place(offset(nut(), x=-dist), A)) < EPS
    staging = place(offset(nut(), x=-FEED), A)
    preview = OUT / "R66_nut_loading.step"
    write_step(preview, [arm, offset(staging, z=-10), staging, n])
    label_step(preview, ["Key", "01 Free side", "02 Lift", "03 Seated"])
    assert solids(readstep(preview)) == 4
    sweep = []
    for travel in [
        0,
        0.10,
        0.25,
        0.49,
        0.6,
        0.95,
        1.3,
        1.9,
        2.1,
        2.40,
        LENGTH - GRIP,
        3,
        5,
        9,
        13,
        16,
        22,
    ]:
        spin = 360 * min(travel, LENGTH - GRIP) / 0.5
        screw = place(offset(turn(button(), (1, 0, 0), spin), x=travel), A)
        hits = [overlap(screw, v) for v in [arm, n, tool]]
        assert max(hits) < EPS, (travel, hits)
        sweep.append((round(travel, 3), round(max(hits), 7)))
    bit = place(xcyl(1.70, GRIP + HEAD_H, 66), A)
    assert max(overlap(bit, s) for s in (arm, n, tool)) < EPS
    # Check fit at representative in-plane offsets without the screw.
    samples = []
    for axis, ang in [("radial", A), ("tangential", A + 90)]:
        for sign in (-1, 1):
            for d in (0.1, 0.15, 0.25):
                v = [sign * d * f(math.radians(ang)) for f in (math.cos, math.sin)]
                target = offset(tool, *v, z=-0.003)
                hit = overlap(arm, target)
                assert hit < EPS if d < 0.2 else hit > 0.01, (axis, sign, d, hit)
                samples.append([axis, round(sign * d, 2), round(hit, 4)])
    return dict(
        seated_solids=4,
        nut_slide_mm=FEED,
        negative_straight_feed_mm3=round(wrong_feed, 5),
        stop_mm3=round(stop, 4),
        wrong_pocket_mm3=round(overlap(arm, regular), 4),
        axial_gap_mm_and_overlap_mm3=phases,
        withdrawal_mm_and_overlap_mm3=sweep,
        lateral_offset_mm_and_overlap_mm3=samples,
    )


def main():
    OUT.mkdir(exist_ok=True)
    arm, a = export("R66_long_key", part("arm"), True)
    tool, t = export("R66_long_pocket", part("tool"), False)
    fail, b = export("R66_short_pocket_control", part("tool", regular=True), False)
    results = trial(arm, tool, fail)
    (OUT / "checks.json").write_text(
        json.dumps(dict(parts=[a, t, b], **results), indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(
        "R66 sample passed. Solid volume of the working pair",
        round(a["solid_cc"] + t["solid_cc"], 2),
        "cm3",
    )


if __name__ == "__main__":
    main()
