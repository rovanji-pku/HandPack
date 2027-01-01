"""Run all 9 placements using identical receivers. Test rack with the arm disengaged."""

from .qualify import *
import itertools


def permute(ids):
    r = Rig(tuple(ids), Trial(0.60, -0.25, 0.32, -0.12, 0.6, axial=True))
    r.demo()
    r.save("demo" if ids == "ABC" else "perm_" + ids)
    records = []
    for i, k in enumerate(ids):

        def e(n):
            return next(p for p in r.events if p["stage"] == n and p["tool"] == k)

        records.append(
            [
                i + 1,
                k,
                MASS[TOOLS.index(k)],
                e("seat")["gap_mm"][2],
                e("latch")["angle"],
                e("free_hold")["xyz_mm"][2],
                e("axial_exit")["gap_mm"][2],
                int(all(a[2] for a in r.checks)),
            ]
        )
    return records


def rack(load=4.2):
    r = Rig(("A",), Trial(mass=load, axial=True))
    r.phase_to("settle", 0.21)
    rows = []
    for i, s in itertools.product(range(3), [-1, 1]):
        v = np.eye(3)[i] * s * 2.0
        r.m.opt.gravity[:] = 9.81 * v
        r.phase_to("rampstep", 0.25)
        r.phase_to("steady", 0.28)
        deck = r.deck("A")
        x, y, z = r.bot["A"].xpos * 1e3 - deck
        ang = np.degrees(math.acos(np.clip(r.bot["A"].xmat[8], -1, 1)))
        bound = max(
            np.linalg.norm(np.array(p[10:13]) - [p[-2], 0, p[-1]]) for p in r.log[-26:]
        )
        rows.append(
            dict(
                axis="XYZ"[i] + ("+" if s == 1 else "-"),
                mass=load,
                g=2,
                x=x,
                y=y,
                z=z,
                slide_x=deck[0],
                slide_z=deck[2],
                tilt=ang,
                max_mm=bound,
                kept=int(
                    bound < 2 and ang < 2.5 and not any(z.number for z in r.d.warning)
                ),
            )
        )
        r.m.opt.gravity[:] = [0, 0, -9.81]
        r.phase_to("floor", 0.21)
    dump("parking", rows)
    print("Parking", rows, flush=True)


def check():
    with cf.ProcessPoolExecutor(max_workers=4) as pool:
        parked = pool.submit(rack)
        trial = list(pool.map(permute, ["ABC", "BCA", "CAB"]))
        parked.result()
    with open(OUT / "permutations.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "slot",
                "tool",
                "kg",
                "mateZ_mm",
                "lock_deg",
                "carry_height_mm",
                "end_gap_mm",
                "success",
            ]
        )
        for group in trial:
            w.writerows(group)
    print("All permutations", len(trial) * 3)


if __name__ == "__main__":
    check()
