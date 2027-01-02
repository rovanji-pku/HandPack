"""Verify the A01/T02 exploded motion using the uncut, untessellated STEP bodies."""

import json, math
from concurrent.futures import ProcessPoolExecutor
from .verify import load
from .parts import (
    ROOT,
    ANGLES,
    site,
    rot,
    offset,
    screw,
    hardware,
    PITCH,
    HEAD_PLANE,
    LENGTH,
    LONG,
)
from .driver import THREAD
from handpack.kernel import pair_check


def audit(q):
    m = {"arm": load("A01"), "tool": offset(load("T02"), z=-q["separation"])}
    for index, theta in enumerate(ANGLES):
        m[f"nut-{index}"] = hardware()[f"Hex_{index+1}"]
        p = rot(screw(), math.degrees(q["spin"]))
        m[f"screw-{index}"] = site(offset(p, z=-q["travel"] - q["separation"]), theta)
    values = pair_check(m, eps=0.00001)
    assert not values["overlap"], (q["frame"], values["overlap"])
    print(q["frame"], values["candidate_pairs"], flush=True)
    return values["candidate_pairs"]


def main():
    frames = json.loads((ROOT.parent / "build/e66/motion.json").read_text())
    unique = {}
    assert len(frames) == 456
    for i, f in enumerate(frames):
        assert f["frame"] == i + 1 and not abs(f["nut"]) > 1e-9
        assert abs(PITCH * f["spin"] / (2 * math.pi) + min(THREAD, f["travel"])) < 1e-6
        assert f["travel"] >= 0 and f["separation"] >= 0
        if f["separation"] > 0:
            assert f["travel"] > HEAD_PLANE + LENGTH + LONG
        unique[tuple(round(f[k], 9) for k in ["travel", "separation", "spin"])] = f
    with ProcessPoolExecutor(3) as pool:
        counts = list(pool.map(audit, unique.values()))
    result = dict(
        pair="A01 + T02",
        frames=len(frames),
        unique_poses=len(unique),
        solids=10,
        intersection_tests=sum(counts),
        threshold_mm3=0.00001,
        maximum_opening_mm=round(max(q["separation"] for q in frames), 4),
        maximum_withdrawal_mm=max(q["travel"] for q in frames),
        failed_frames=[],
    )
    (ROOT / "motion.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(result)


if __name__ == "__main__":
    main()
