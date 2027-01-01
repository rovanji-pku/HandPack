"""Mechanical comparison. Prescribed overloads are used in simulation only.
The reported normal load is the sum of projected constraint forces at the wrist contact pairs.
Motion profiles within each fixed / compliant pair are identical for the overtravel cases.
"""

from .simulate import *
from concurrent.futures import ProcessPoolExecutor


class Meter:
    def __init__(self, r):
        self.r = r
        self.rows = []
        self.mask = np.asarray(
            [
                r.m.body(int(i)).name in ("probe_carriage", "wrist")
                for i in r.m.geom_bodyid
            ]
        )
        self.temp = np.zeros(6)
        self.offset = r.d.time

    def __call__(self):
        r = self.r
        F = np.zeros(3)
        for j, c in enumerate(r.d.contact):
            a, b = c.geom
            if self.mask[a] == self.mask[b]:
                continue
            mj.mj_contactForce(r.m, r.d, j, self.temp)
            F += (1 if self.mask[b] else -1) * (c.frame.reshape(3, 3).T @ self.temp[:3])
        x, _, z = r.deck()
        self.rows.append([r.d.time - self.offset, *F, x, z, *r.gaps()])


def attempt(args):
    index, free, dt, mass, offset, over, v, pre = args
    r = Rig(
        ("B",),
        Trial(
            dx=offset,
            tilt=1.0 if offset else 0.0,
            yaw=2 if offset else 0.0,
            mass=mass,
            compliant=free,
            dt=dt,
            prebias=pre,
        ),
    )
    g = Meter(r)
    r.after_contact = g
    why = ""
    try:
        if over == 0.0:
            r.insert("B")
        else:
            r.phase_to("stabilise", 0.24, (offset, 0, 10.0))
            g = Meter(r)
            r.after_contact = g
            # Reproducible position error with a finite 85 N/mm virtual servo.
            # Split the path into a ramp and a static hold to report each metric separately.
            r.phase_to("push", 1.5 * (10 + over) / v, (offset, 0, -over), mode="firm")
            r.phase_to("stationary", 0.24, mode="firm")
    except RuntimeError as e:
        why = str(e)[:90]
    q = np.asarray(g.rows)
    peak = np.max(q[:, 3])
    avg = np.mean(q[-round(0.08 / dt) :, 3])
    vec = np.linalg.norm(q[:, 1:4], axis=1)
    tr = [float(np.max(abs(q[:, 4]))), float(-min(q[:, 5])), float(max(q[:, 5]))]
    if (
        mass == 1.85
        and dt == 0.000125
        and offset == 0
        and over == 1.2
        and v == 40.0
        and pre == 0
    ):
        with (OUT / ("compliant_curve.csv" if free else "fixed_curve.csv")).open(
            "w", newline=""
        ) as f:
            w = csv.writer(f)
            w.writerow(["t", "Fx", "Fy", "Fz", "X_mm", "Z_mm", "dx", "dy", "dz"])
            w.writerows(q[::4].round(7))
    return dict(
        index=index,
        independent=int(free),
        dt_ms=dt * 1000,
        kg=mass,
        error_X_mm=offset,
        overrun_mm=over,
        program_peak_mm_s=v,
        bias_kg=pre,
        peak_Fz_N=peak,
        mean_last80ms_Fz_N=avg,
        peak_resultant_N=vec.max(),
        peak_abs_X_mm=tr[0],
        down_mm=tr[1],
        up_mm=tr[2],
        end_gap_Z_mm=r.gaps()[2],
        hard_stop=int(tr[0] >= 2.20 or tr[1] >= 3 or tr[2] >= 0.75),
        notes=why,
    )


def main():
    specs = [
        (1.85, 0, o, v, 0.0)
        for o in (0.35, 0.7, 1.2, 2.5, 4.0)
        for v in (20.0, 40.0, 80.0)
    ]
    specs += [
        (m, dx, 0.0, 0.0, bias)
        for m in [1.60, 1.85, 2.4, 4.2]
        for dx in [-2.0, 0.0, 2.0]
        for bias in [0.0]
    ]
    specs += [(1.85, 0, 1.2, 40.0, p) for p in (-0.35, 0.35)]
    tasks = [
        (i, b, dt, *s)
        for i, s in enumerate(specs)
        for b in (False, True)
        for dt in (0.00025, 0.000125)
    ]
    with ProcessPoolExecutor(max_workers=4) as pool:
        out = []
        with (OUT / "impact.csv").open("w", newline="") as f:
            for a in pool.map(attempt, tasks):
                if not out:
                    w = csv.DictWriter(f, fieldnames=list(a))
                    w.writeheader()
                w.writerow(a)
                out.append(a)
                f.flush()
                if a["index"] == 7:
                    print(a, flush=True)
    print("cases", len(out), "errors", sum(bool(u["notes"]) for u in out), flush=True)


if __name__ == "__main__":
    main()
