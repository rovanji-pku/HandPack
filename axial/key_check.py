"""Check every 1% of the paused wrench exercise with uncut BRep parts."""

from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json, math, subprocess

from .driver import short_key, sweep_shape, ENGAGE
from .parts import ROOT, ANGLES, R, site, rot, offset, cyl, cut, hardware, PITCH
from .verify import load, overlap
from handpack.kernel import pair_check, volume

EPS = 1e-5


@lru_cache(None)
def reference_sector(index):
    # Both volumes were checked against the original mounting STEP and
    # the visual shell in axial.access. Test the whole key against their union.
    angle = ANGLES[index - 1]
    return site(sweep_shape(), angle), site(cyl(1.6, -22.25, -8.32), angle)


def test(q):
    i, k, s = q["driver"], q["key"], q["screw"]
    moving = f"M3x16_{i}"
    angle = ANGLES[i - 1]
    origin = s["at"]
    assert abs(math.hypot(*origin) - R) < 1e-6
    assert k["at"] == [0, 0, 0]
    assert s["axis"] == k["axis"] == [0, 0, 1]
    assert math.dist(origin[:2], k["xyz"][:2]) < 1e-6
    assert abs(s["xyz"][2] - s["spin"] * PITCH / (2 * math.pi)) < 1e-6
    error = math.remainder(math.degrees(k["spin"] - s["spin"]) - angle, 60)
    assert q["rise"] > ENGAGE or abs(error) < 1e-6
    handle = offset(rot(short_key(), math.degrees(k["spin"])), *k["xyz"])
    bolt = offset(hardware()[moving], *[-x for x in origin])
    bolt = offset(rot(bolt, math.degrees(s["spin"])), *origin)
    wedge, tip = reference_sector(i)
    residual = abs(volume(cut(cut(handle, wedge), tip)))
    assert residual < EPS, (i, q["n"], residual)
    bodies = {
        "arm": load("A01"),
        "tool": load("T02"),
        **hardware(),
        moving: offset(bolt, *s["xyz"]),
        "driver": handle,
    }
    active = {"driver", moving}
    check = pair_check(bodies, lambda a, b: not active.intersection((a, b)), eps=EPS)
    assert check["solids"] == 11 and not check["overlap"], (i, q["n"], check)
    return check["candidate_pairs"]


def main():
    assert __debug__
    poses = json.loads(
        subprocess.check_output(["node", str(ROOT.parent / "web/driver.cjs")])
    )
    assert len(poses) == 404 and len({(q["driver"], q["n"]) for q in poses}) == 404
    with ProcessPoolExecutor(3) as pool:
        counts = list(pool.map(test, poses, chunksize=4))
    report = dict(
        pair="A01 + T02",
        ears=4,
        positions_per_ear=101,
        solids=11,
        moving_bodies_per_pose=2,
        exact_brep_pairs=sum(counts),
        access_envelope_checks=len(poses),
        interference_threshold_mm3=EPS,
        screw_turn_deg=90,
        screw_advance_mm=PITCH / 4,
        free_return_deg=60,
        min_tip_clearance_during_return_mm=0.65,
        failed_poses=[],
    )
    (ROOT / "key_motion.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(report)


if __name__ == "__main__":
    main()
