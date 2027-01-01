"""Apply the actual JavaScript timeline to unsectioned CAD. Needs Node.js."""

import json, math, subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from handpack.kernel import turn, offset, rot, readstep, check, pair_check
from .parts import ROOT, ANGLES, NUT_R, hardware

OUT = ROOT / "fit"


@lru_cache(None)
def geometry():
    def local(s):
        return check(offset(rot(s, -ANGLES[0]), x=-NUT_R))

    return dict(
        key=local(readstep(OUT / "R66_long_key.step")),
        socket=local(readstep(OUT / "R66_long_pocket.step")),
        nut=local(hardware()["Square_1"]),
        screw=local(hardware()["M3x8_1"]),
    )


def trial(frame):
    result = {}
    for k, m in frame["poses"].items():
        s = geometry()[k]
        if m["spin"]:
            s = turn(s, tuple(m["axis"]), math.degrees(m["spin"]), tuple(m["at"]))
        result[k] = offset(s, *m["xyz"])
    check0 = pair_check(result, eps=1e-5)
    assert len(result) == 4 and not check0["overlap"], (frame["percent"], check0)
    return check0["candidate_pairs"]


def main():
    source = ROOT.parent / "web/station.cjs"
    frames = json.loads(subprocess.check_output(["node", str(source)]))
    assert [p["percent"] for p in frames] == list(range(101))
    with ProcessPoolExecutor(2) as pool:
        counts = list(pool.map(trial, frames))
    report = dict(
        frames=len(counts),
        from_percent=0,
        to_percent=100,
        increment_percent=1,
        assembly_solids=4,
        body_pair_observations=6 * len(counts),
        exact_brep_pairs=sum(counts),
        intersection_threshold_mm3=0.00001,
        failed_frames=[],
    )
    (OUT / "sequence.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(report)


if __name__ == "__main__":
    main()
