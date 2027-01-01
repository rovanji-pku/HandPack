"""Same load, same assembly, with or without radial dogs. The only ablation is the contact pair."""

from .simulate import *
from .qualify import read_metrics
from concurrent.futures import ProcessPoolExecutor


def torsion(args):
    clr, dt = args
    r = Rig(
        ("A",),
        Trial(dx=2.0, tilt=1.0, yaw=2.0, mass=4.2, axial=True, dt=dt, clearance=clr),
    )
    r.insert("A")
    r.couple("A")
    r.leave("A")
    r.phase_to("settle", 0.18, mode="stiff")
    rows = []
    previous = 0
    for Nm in [0, 4, 8, 16, 0, -4, -8, -16, 0, 16, -16, 0]:
        for j in range(1, 9):
            r.external["A"][5] = previous + (Nm - previous) * j / 8.0
            r.phase_to("ramp", 0.015, mode="stiff")
        previous = Nm
        r.phase_to("hold", 0.20, mode="stiff")
        a = r.w.xmat.reshape(3, 3).T @ r.bot["A"].xmat.reshape(3, 3)
        yaw = float(np.degrees(np.arctan2(a[1, 0], a[0, 0])))
        tau = 0.0
        peak = 0.0
        count = 0
        vf = np.zeros(6)
        for j, c in enumerate(r.d.contact):
            b1, b2 = c.geom
            if int(r.masks[b1] | r.masks[b2]) != KEYHEAD | KEYWALL:
                continue
            mj.mj_contactForce(r.m, r.d, j, vf)
            F = c.frame.reshape(3, 3).T @ vf[:3] * (1 if r.masks[b2] == KEYWALL else -1)
            tau += np.cross(c.pos - r.bot["A"].xpos, F) @ r.w.xmat.reshape(3, 3)[:, 2]
            peak = max(peak, float(vf[0]))
            count += 1
        row = dict(
            per_side_mm=clr,
            dt_ms=dt * 1000,
            applied_Nm=Nm,
            relative_yaw_deg=yaw,
            tangent_R50_mm=np.radians(abs(yaw)) * 50,
            contact_torque_Nm=tau,
            active_contacts=count,
            max_normal_N=peak,
            axial_gap_mm=r.gaps()[2],
            angle_deg=r.angle(),
            pogo_compression_mm=r.get("compress") * 1000,
        )
        rows.append(row)
        assert (
            abs(r.angle() - 30) < 1.15
            and abs(r.gaps()[2]) < 0.35
            and not any(a.number for a in r.d.warning)
        )
    print(
        args,
        max(r["relative_yaw_deg"] for r in rows)
        - min(r["relative_yaw_deg"] for r in rows),
        flush=True,
    )
    return rows


if __name__ == "__main__":
    cases = [
        (a, b)
        for a in (-1, 0.010, 0.015, 0.020, 0.025, 0.030, 0.05, 0.09)
        for b in (0.00025, 0.000125)
    ]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = sum(pool.map(torsion, cases), [])
    with open(RES / "key_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
