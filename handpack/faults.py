"""Causal interruption tests; these are simulated failures, never execute on hardware."""

from .simulate import Rig, Trial, DOG, FORK, DT
import math, json, numpy as np
from .geometry import *


def loss(tag):
    r = Rig(("A",), Trial(mass=1.9, axial=True))
    d = r.d
    r.insert("A")
    if tag == "no_motor":
        r.motor["spin_driveA"].disabled = True
    if tag == "no_dog":
        # Remove both directions of the drive contact pair. All joint and servo gains unchanged.
        for i, a in enumerate(r.m.geom_contype):
            if a in (DOG, FORK):
                r.m.geom_conaffinity[i] = 0
                r.m.geom_contype[i] = 0
    if tag == "withdrawal_drive_off":
        r.couple("A")
        r.leave("A")
        r.motor["eccA"].disabled = True
    if tag == "stuck_gate":
        r.motor["spin_gateA_L"].disabled = True
    stop = ""
    try:
        if tag == "withdrawal_drive_off":
            r.deposit("A")
        else:
            r.couple("A")
    except RuntimeError as e:
        stop = str(e).split("failed")[0].strip()
    result = dict(
        test=tag,
        stop=stop,
        angle_deg=float(r.angle()),
        slider_mm=float(r.get("driveA") * 1000),
        bolt_mm=float(r.get("detA") * 1000),
        gates_mm=[float(r.get("gateA_" + a) * 1000) for a in ["L", "R"]],
        lifted=bool(r.bot["A"].xpos[2] > 0.01),
    )
    result["pass"] = bool(stop) and not result["lifted"]
    if tag in ("no_motor", "no_dog"):
        result["pass"] &= abs(r.angle()) < 2.0
    if tag == "withdrawal_drive_off":
        result["pass"] &= abs(r.angle() - 30) < 1.2 and "bolt_out" in stop
    return result


def brake(on):
    r = Rig(("A",), Trial(mass=4.2, axial=True))
    r.phase_to("settle", 0.2)
    for a in ["L", "R"]:
        r.motor["spin_gateA_" + a].disabled = True
    r.brake = 0.08 if on else 0.000035
    r.m.opt.gravity[:] = [0, -19.62, 0]
    r.phase_to("lateral", 0.31)
    d = max(r.get("gateA_L"), r.get("gateA_R")) * 1e3
    return dict(
        test="brake_" + str(on),
        vertical_gate_travel_mm=float(d),
        tilt_deg=math.degrees(math.acos(np.clip(r.bot["A"].xmat[8], -1.0, 1.0))),
        passed=bool(d < 0.5 if on else d > 1.0),
    )


def misaligned():
    r = Rig(("A",), Trial(dx=3.5))
    try:
        r.insert("A")
    except RuntimeError as e:
        return {"test": "3.5mm_refusal", "pass": "approach_bound" in str(e)}
    return {"test": "3.5mm_refusal", "pass": False}


if __name__ == "__main__":
    import math

    rows = (
        [loss(k) for k in ["no_motor", "no_dog", "withdrawal_drive_off", "stuck_gate"]]
        + [brake(b) for b in (True, False)]
        + [misaligned()]
    )
    print(rows)
    (RES / "physics/faults.json").write_text(json.dumps(rows, indent=1))
    assert all(n.get("pass", n.get("passed")) for n in rows)
