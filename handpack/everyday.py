"""Paired normal-use approach comparison. Synthetic small offsets, not a field specification."""

from .impact import *


def run(s):
    k, dx, dy, c = s
    r = Rig(
        (k,),
        Trial(dx=dx, dy=dy, tilt=0.32, roll=-0.12, yaw=0.60, dt=0.000125, compliant=c),
    )
    g = Meter(r)
    r.after_contact = g
    ok = 1
    why = ""
    try:
        r.insert(k)
        r.after_contact = None
        r.couple(k)
        r.leave(k)
        r.deposit(k)
    except RuntimeError as ex:
        ok = 0
        why = str(ex)
    a = np.asarray(g.rows)
    return dict(
        hand=k,
        x=dx,
        y=dy,
        compliant=int(c),
        success=ok,
        max_Fz_N=a[:, 3].max(),
        max_lateral_N=np.linalg.norm(a[:, 1:3], axis=1).max(),
        stroke_X_mm=abs(a[:, 4]).max(),
        stroke_down_mm=-min(a[:, 5]),
        return_X_mm=r.deck()[0],
        return_Z_mm=r.deck()[2],
        why=why,
    )


if __name__ == "__main__":
    tasks = [
        (k, x, y, c)
        for k in TOOLS
        for x, y in [
            (0.0, 0.0),
            (0.60, -0.25),
            (-0.60, 0.25),
            (0.35, 0.50),
            (-0.35, -0.50),
        ]
        for c in (True, False)
    ]
    with ProcessPoolExecutor(max_workers=4) as pool:
        a = list(pool.map(run, tasks))
        with (OUT / "everyday.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(a[0]))
            w.writeheader()
            w.writerows(a)
    print("Checks", len(a), sum(x["success"] for x in a), flush=True)
    for i in (0, 1):
        rows = [q for q in a if q["compliant"] == i]
        print(
            i,
            "peak",
            max(u["max_Fz_N"] for u in rows),
            "median",
            np.median([u["max_Fz_N"] for u in rows]),
            flush=True,
        )
