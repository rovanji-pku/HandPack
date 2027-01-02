"""Tool-side screw and key motion. Physical geometry in the local bolt frame."""

from .parts import *
from .build import write_step, label_step, readstep, solids
from .verify import load, overlap, EPS
from handpack.kernel import (
    prism,
    extrude,
    gp_Ax1,
    gp_Dir,
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeFace,
    BRepPrimAPI_MakeRevol,
    bbox,
    pair_check,
)
import json

STAGE = (
    HEAD_PLANE + LENGTH + LONG + 0.25
)  # tips clear the deepest pilot at initial assembly
THREAD = HEAD_PLANE + LENGTH - NUT_PLANE
ENGAGE = 1.20


@lru_cache(None)
def short_key():
    """2.5 mm nominal hex, represented at 2.48 AF. 45 mm radial reach."""
    r = 2.48 / math.sqrt(3.0)
    points = [xy(r, 60 * i) for i in range(6)]
    start = -4.35
    bend = 3.0
    a = prism(points, start, 0)
    loop = BRepBuilderAPI_MakePolygon()
    for x, y in points:
        loop.Add(P(x, y, start))
    loop.Close()
    face = BRepBuilderAPI_MakeFace(loop.Wire()).Face()
    axis = gp_Ax1(P(bend, 0, start), gp_Dir(0, -1, 0))
    elbow = BRepPrimAPI_MakeRevol(face, axis, math.pi / 2, True).Shape()
    bar = extrude([(bend, y, start - bend + x) for x, y in points], (45 - bend, 0, 0))
    return check(clean(fuse(fuse(a, elbow), bar)), "2.5 AF driver gauge")


def sweep_shape():
    # Outward sector covers each 60 degree re-indexing stroke and the
    # radial approach to a withdrawn bit. A separate gauge covers the tip.
    m = math.tan(math.radians(32))
    x0, x1 = -1.7, 50
    y0, y1 = 3.1 + m * x0, 3.1 + m * x1
    return prism([(x0, -y0), (x1, -y1), (x1, y1), (x0, y0)], -22.25, -10.15)


def positions(travel):
    spin = -360 * min(THREAD, travel) / PITCH
    clock = (spin + 30) % 60 - 30
    b = offset(rot(screw(), spin), z=-travel)
    key = offset(rot(short_key(), clock), z=HEAD_PLANE - HEAD_H - travel + ENGAGE)
    return b, key


def test():
    arm, tool = load("A01"), load("T02")
    d = short_key()
    envelope = sweep_shape()
    tip = cyl(1.60, -22.25, -8.32)
    assert -bbox(d).Get()[2] < 8.80
    for theta in ANGLES:
        assert overlap(tool, site(envelope, theta)) < EPS
        assert overlap(tool, site(tip, theta)) < EPS
    samples = []
    # Sweep the bend against the clearance volume including the end of
    # the stroke. Allow the key to lift out at each 60° re-index.
    for deg in (-30, -20, -10, 0, 10, 20, 30):
        for root in (-13.30, HEAD_PLANE - HEAD_H + ENGAGE):
            q = offset(rot(d, deg), z=root)
            residual = cut(cut(q, envelope), tip)
            from handpack.kernel import volume

            assert abs(volume(residual)) < EPS, (deg, root, volume(residual))
    for travel in [
        THREAD,
        3.0,
        2.75,
        2.5,
        2.25,
        2.0,
        1.75,
        1.5,
        1.25,
        1.0,
        0.75,
        0.5,
        0.25,
        0.1,
        0.04,
        0,
    ]:
        b, key = positions(travel)
        # Thread geometry is smooth. Test the internal hex and both bearing planes.
        assert overlap(b, key) < EPS and overlap(b, nut()) < EPS
        samples.append(round(travel, 5))
    # A single gauge illustrates the first thread engagement with all
    # the bolts still at the same axial position.
    solids0 = {"Arm A01": arm, "Tool T02": tool}
    for i, theta in enumerate(ANGLES):
        s, key = positions(THREAD)
        solids0[f"M3x16 {i+1}"] = site(s, theta)
        solids0[f"Nut {i+1}"] = site(nut(), theta)
        if i == 0:
            solids0["2.5 AF short hex gauge"] = site(key, theta)
    r = pair_check(solids0, eps=EPS)
    assert not r["overlap"], r
    path = ROOT / "examples/E66_A01_T02_key.step"
    write_step(path, list(solids0.values()))
    label_step(path, list(solids0))
    q = readstep(path)
    assert solids(q) == 11
    check(q, "installed driver", False)
    info = dict(
        recess_mm=round(HEIGHT_TOOL + HEAD_PLANE - HEAD_H, 3),
        staged_tip_z_mm=round(HEAD_PLANE + LENGTH - STAGE, 3),
        staged_head_z_mm=round(HEAD_PLANE - HEAD_H - STAGE, 3),
        socket_AF_mm=2.5,
        tip_engagement_mm=ENGAGE,
        maximum_leg_mm=8.8,
        handle_mm=45,
        modeled_stroke_deg=60,
        turns=round(THREAD / PITCH, 3),
        travel_samples_mm=samples,
        assembly_check=r,
    )
    (ROOT / "driver.json").write_text(
        json.dumps(info, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(info, flush=True)


if __name__ == "__main__":
    test()
