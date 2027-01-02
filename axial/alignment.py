"""Check translation and yaw at the fully seated, unloaded E66 joint.

The arm plate, its nuts and the screws are coaxial. The unfastened tool
plate rotates about the centre of the joint, then translates in global XY.
"""

from concurrent.futures import ProcessPoolExecutor
import csv
import math
from .parts import (
    ROOT,
    R,
    ANGLES,
    GAP,
    RELIEF,
    BY_ID,
    xy,
    offset,
    rot,
    hardware,
    compound,
)
from .verify import EPS, load, overlap


def clearance(offset_xy, yaw_deg):
    """Exact nominal flank margin for a round pilot in a round or slotted seat."""
    margins = []
    for i, angle in enumerate(ANGLES):
        a = math.radians(angle + yaw_deg)
        x, y = xy(R, angle)
        x -= offset_xy[0]
        y -= offset_xy[1]
        along = x * math.cos(a) + y * math.sin(a) - R
        cross = y * math.cos(a) - x * math.sin(a)
        remaining = max(0.0, abs(along) - (RELIEF if i else 0.0))
        margins.append(GAP - math.hypot(remaining, cross))
    return min(margins)


def cases():
    for angle in range(0, 360, 45):
        for move, yaw in (
            (0.15, 0.0),
            (0.25, 0.0),
            (0.10, -0.10),
            (0.10, 0.10),
            (0.15, 0.20),
        ):
            yield "A01", "T02", angle, move, yaw
    for yaw in (-0.35, -0.30, 0.30, 0.35):
        yield "A01", "T02", 0, 0, yaw
    # Exercise every other exported STEP against an actual opposite plate.
    for k in BY_ID:
        if k in ("A01", "T02"):
            continue
        a, t = (k, "T02") if k.startswith("A") else ("A01", k)
        for angle, move, yaw in [(45, 0.10, -0.10), (0, 0, 0.35)]:
            yield a, t, angle, move, yaw


def evaluate(case):
    a, t, phi, move, yaw = case
    d = xy(move, phi)
    margin = clearance(d, yaw)
    q = offset(rot(load(t), yaw), x=d[0], y=d[1])
    v = overlap(load(a), q)
    # Check the tools and head paths separately from geometric pilot refusal.
    bolt = compound([s for k, s in hardware().items() if k.startswith("M3")])
    b = overlap(bolt, q) if margin > 0 else None
    assert abs(margin) > 0.001
    if margin > 0:
        assert v < EPS and b < EPS, (case, margin, v, b)
    else:
        assert v > EPS, (case, margin, v)
    row = dict(
        arm=a,
        tool=t,
        offset_direction_deg=phi,
        offset_mm=move,
        yaw_deg=yaw,
        min_pilot_margin_mm=round(margin, 6),
        overlap_mm3=round(v, 7),
        seated_screw_interference_mm3=round(b, 7) if b is not None else "",
        result="clear" if margin > 0 else "blocked",
    )
    print(a, t, phi, move, yaw, row["result"], flush=True)
    return row


def main():
    assert __debug__
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(evaluate, cases()))
    with (ROOT / "alignment.csv").open("w", encoding="utf8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "poses,", sum(q["result"] == "clear" for q in rows), "clear")


if __name__ == "__main__":
    main()
