"""Regenerate validation. No physical actuator or third-party hardware is required."""

import math, time, json, os, sys, csv
import numpy as np
from pathlib import Path
import concurrent.futures as cf
from .simulate import *


def dump(name, rows):
    with open(OUT / (name + ".csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def read_metrics(r):
    k = r.current
    wi = r.w.xmat.reshape((3, 3))
    ti = r.bot[k].xmat.reshape((3, 3))
    rot_err = np.rad2deg(np.arccos(np.clip((np.trace(ti.T @ wi) - 1) / 2, -1, 1)))
    tilt = np.degrees(math.acos(np.clip(ti[:, 2] @ wi[:, 2], -1, 1)))
    sep = r.gaps()
    return np.array(
        [
            np.linalg.norm(sep),
            rot_err,
            tilt,
            abs(r.angle() - 30),
            r.get("det" + k) * 1000,
            sep[2],
            r.get("spring" + k) * 1000,
        ]
    )


def runone(c):
    a = c.__dict__.copy()
    reason = ""
    r = Rig(("A",), c)
    try:
        r.demo()
    except RuntimeError as e:
        reason = str(e)

    def val(phase, key, fn=lambda a: a):
        return next((fn(p[key]) for p in r.events if p["stage"] == phase), None)

    held = [
        line
        for line in r.log
        if line[1] in ("slide_out", "lift", "free_hold", "lower", "slide_in")
    ]
    s = max([np.linalg.norm(np.array(v[3:6]) - v[10:13]) for v in held], default=0)
    if s > 0.55:
        reason = reason or "gap in transfer"
    a.update(
        success=int(not reason),
        seatZ=val("seat", "gap_mm", lambda a: a[2]),
        lockDeg=val("latch", "angle"),
        liftZ=val("free_hold", "xyz_mm", lambda a: a[2]),
        finalGap=val("axial_exit", "gap_mm", lambda a: a[2]),
        transferGap=round(s, 4),
        trim=sum(e["stage"] == "align_lock" for e in r.events),
        T=r.d.time,
        reason=reason,
    )
    return a


def sweep(n=48):
    conditions = []
    # Signed errors, paired with gravity on detachable tool. Challenge axes and diagonal starts.
    for idx in range(n):
        a = 2 * math.pi * (idx % 8) / 8
        level = idx // 8
        b = a + math.pi * ([0, 1 / 2, 1, 3 / 2, 3 / 4, 5 / 4][level % 6])
        mass = [1.60, 2.40, 4.2, 4.2, 4.2, 4.2][level % 6]
        conditions.append(
            Trial(
                round(2 * math.cos(a), 5),
                round(2 * math.sin(a), 5),
                round(math.cos(b), 5),
                round(-math.sin(b), 5),
                2 * (-1) ** (level + idx),
                mass,
                [1.0, 1.0, 0.85, 1.0, 1.15, 1.25][level % 6],
                axial=True,
            )
        )
    conditions.extend(
        [
            Trial(mass=4.2, axial=True),
            Trial(mass=4.2, dt=0.000125, axial=True),
            Trial(2, 0, 1, 0, 2, 4.2, 1.0, 0.000125, True),
        ]
    )
    with cf.ProcessPoolExecutor(max_workers=5) as ex:
        rows = list(ex.map(runone, conditions))
    dump("sweep", rows)
    print("Result", sum(x["success"] for x in rows), "/", len(rows))
    for a in rows:
        if not a["success"]:
            print(a, flush=True)


def loads(mult=1):
    # Conservation of force: all bodies incl collar and pin actually see gravity vector.
    rows = []
    r = Rig(("A",), Trial(mass=4.2, axial=True, dt=DT / mult))
    r.insert("A")
    r.couple("A")
    r.leave("A")
    r.phase_to("upright_stiffen", 0.25, mode="stiff")
    cases = []
    for level in [1.0, 2.0]:
        for axis in range(3):
            for sg in (-1, 1):
                v = np.zeros(3)
                v[axis] = sg * level
                cases.append(
                    ("XYZ"[axis] + ("+" if sg > 0 else "-") + str(int(level)), v, 0.0)
                )
    for v in [[1, 1, 1], [-1, -1, -1], [1, -1, 0], [-1, 1, 0], [1, 1, 0], [-1, -1, 0]]:
        cases.append(
            ("DIAG" + str(len(cases)), 2 * np.array(v) / np.linalg.norm(v), 0.0)
        )
    for torque in [16.0, -16.0]:
        cases.append(("TWIST" + str(int(torque)), np.array([0, 0, -2.0]), torque))
    # Sweep triangular moment worst case about 3-tab pattern
    for d in range(0, 360, 30):
        if d % 90:
            cases.append(
                (
                    "AZ" + str(d),
                    np.array([2 * math.cos(rad(d)), 2 * math.sin(rad(d)), 0]),
                    0.0,
                )
            )
    g0 = np.array([0.0, 0.0, -1.0])
    m = r.m
    dt = r.dt
    for label, g, tor in cases:
        ms = []
        settled = []
        cn = []
        for k in range(1, 21):
            m.opt.gravity[:] = 9.81 * (g0 + (g - g0) * (k / 20))
            r.external["A"][5] = tor * k / 20
            r.phase_to(label, 0.01, mode="stiff")
            ms.append(read_metrics(r))
        # Sampling every 10 ms, wait 0.4 s (last 0.1 s used for steady data)
        for k in range(40):
            r.phase_to(label, 0.01, mode="stiff")
            vec = read_metrics(r)
            ms.append(vec)
            if k >= 30:
                settled.append(vec)
            cn.append(
                sum(
                    1
                    for c in r.d.contact
                    if r.m.geom_contype[c.geom1] in (TABS_BIT, COLLAR)
                    or r.m.geom_contype[c.geom2] in (TABS_BIT, COLLAR)
                )
            )
        ma = np.max(ms, axis=0)
        mn = np.min(ms, axis=0)
        avg = np.mean(settled, axis=0)
        ok = (
            ma[0] < 0.65
            and ma[2] < 1.4
            and ma[1] < 1.75
            and ma[3] < 1.15
            and ma[4] < 0.45
            and not any(q.number for q in r.d.warning)
        )
        rows.append(
            dict(
                case=label,
                gx=g[0],
                gy=g[1],
                gz=g[2],
                force_N=round(4.2 * np.linalg.norm(g) * 9.81, 3),
                Mxy_Nm=round(4.2 * 0.2 * 9.81 * np.linalg.norm(g[:2]), 3),
                Tz_Nm=tor,
                peak_mm=round(ma[0], 5),
                peak_angle_deg=round(ma[1], 5),
                peak_tilt_deg=round(ma[2], 5),
                ring_error_deg=round(ma[3], 5),
                pin_out_mm=round(ma[4], 5),
                avg_z_gap=round(avg[5], 5),
                collar_min_mm=round(mn[6], 4),
                collar_max_mm=round(ma[6], 4),
                min_lug_contacts=min(cn),
                retained=int(ok),
            )
        )
        for k in range(1, 21):
            m.opt.gravity[:] = 9.81 * (g + (g0 - g) * k / 20)
            r.external["A"][5] = tor * (1 - k / 20)
            r.phase_to("restore", 0.01, mode="stiff")
        r.phase_to("restore", 0.15, mode="stiff")
        print(label, round(ma[0], 3), round(ma[2], 3), "pass", int(ok), flush=True)
    dump("loads" + str(mult), rows)


def negative():
    rows = []
    # A control: hold the arm on the seat but DO NOT turn the ring.
    t = Rig(("A",), Trial(mass=4.2, axial=True))
    t.insert("A")
    t.phase_to("pull_without_lock", 0.32, (0.0, 0.0, 20.0), mode="firm")
    rows.append(
        dict(
            case="no_rotation",
            value=round(t.gaps()[2], 4),
            unit="mm",
            passed=int(
                t.gaps()[2] > 18 and t.bot["A"].xpos[2] - 0.001 * t.deck()[2] < 0.0002
            ),
        )
    )
    t.save("no_rotation")
    # Deliberately withhold the engage command to the plunger; the open-gate transition must be vetoed.
    r = Rig(("A",), Trial(axial=True))
    r.insert("A")
    r.phase_to("partial_lock", 0.24, mode="soft", fork=0.0)
    rows.append(
        dict(
            case="partial_lock",
            value=round(r.angle(), 3),
            unit="deg",
            passed=int(abs(r.angle() - 30) > 5 and r.get("gateA_L") < 0.0002),
        )
    )
    # Obstruct the drive by keeping the positive lock engaged, and apply reverse torque while undocked.
    r = Rig(("A",), Trial(mass=4.2, axial=True))
    r.insert("A")
    r.couple("A")
    r.leave("A")
    r.d.xfrc_applied[r.d.body("collarA").id, 5] = -1.5
    r.phase_to("backdrive", 0.2, mode="stiff")
    rows.append(
        dict(
            case="anti_reverse",
            value=round(r.angle(), 3),
            unit="deg @1.5Nm",
            passed=int(r.angle() > 28.8 and r.get("detA") < 0.0004),
        )
    )
    dump("negative", rows)
    print(rows)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["negative", "loads", "fine", "sweep"]:
        if name == "negative":
            negative()
        if name == "loads":
            loads()
        if name == "fine":
            loads(2)
        if name == "sweep":
            sweep()
        if name == "quick":
            sweep(8)
