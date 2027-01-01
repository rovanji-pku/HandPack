"""Free-hang causal A/B check. The only external couple in the test is a declared disturbance."""

from .simulate import *


def test(intact):
    r = Rig(("A",), Trial(mass=4.2, axial=True))
    r.insert("A")
    r.couple("A")
    r.leave("A")
    if not intact:
        for i, a in enumerate(r.m.geom_contype):
            if a in (STOP, LATCH):
                r.m.geom_conaffinity[i] = 0
                r.m.geom_contype[i] = 0
    # Disturb collar, cut all electrical torque. The gripper is only 60 mm above dock level.
    for key in r.motor:
        r.motor[key].disabled = True
    r.d.xfrc_applied[r.d.body("collarA").id, 5] = -1.5
    force = np.zeros(6)
    mx = 0.0
    gap = 0.0
    a0 = float(r.angle())
    for i in range(105):
        r.phase_to("reverse_disturbance", 0.001, mode="stiff")
        for j, c in enumerate(r.d.contact):
            if r.masks[c.geom1] | r.masks[c.geom2] == STOP | LATCH:
                mj.mj_contactForce(r.m, r.d, j, force)
                mx = max(mx, float(force[0]))
        gap = max(gap, float(np.linalg.norm(r.gaps())))
        if gap > 5 or r.angle() < 4:
            break
    return dict(
        intact=intact,
        angle0=a0,
        angle_end=float(r.angle()),
        react_N=mx,
        peak_gap_mm=gap,
        t_ms=i + 1,
    )


if __name__ == "__main__":
    a, b = test(True), test(False)
    print(a, b)
    (OUT / "pawl_AB.json").write_text(json.dumps([a, b], indent=1))
    assert a["angle_end"] > 28 and a["react_N"] > 5 and b["angle_end"] < 18
