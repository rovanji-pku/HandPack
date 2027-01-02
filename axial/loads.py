"""Static demand on a closed E66 face, for comparison with R66. N, mm, MPa."""

import csv, json, itertools
import numpy as np
from direct.loads import (
    LOAD_KG,
    G,
    COM_MM,
    TOL,
    datum,
    matrix,
    closure,
    reference_tests,
)
from .parts import ROOT, ANGLES, BY_ID
from .verify import load
from manual.coverage import LIMITS


def extreme(basis):
    """Maximum incipient edge lift under 1 g in any direction, for an axial COM."""
    mom, pts = basis
    assert np.allclose(COM_MM[:2], 0)
    z = COM_MM[2]
    p = pts @ np.linalg.inv(mom)
    sensitivity = p @ np.array([[0.0, 0.0, 1.0], [-z, 0, 0], [0, -z, 0]]) / p[:, 0:1]
    norms = np.linalg.norm(sensitivity, axis=1)
    i = int(np.argmax(norms))
    force = -LOAD_KG * G * sensitivity[i] / norms[i]
    target = norms[i] * LOAD_KG * G
    assert abs(closure(basis, force, np.cross(COM_MM, force))[0] - target) < 1e-6
    return target, force / (LOAD_KG * G)


def case(a, t, tol):
    patch = datum(a, tol, load).intersection(datum(t, tol, load))
    K = matrix(patch)
    total, vec = extreme(K)
    return K, patch.area, total, vec


def save(name, rows):
    with (ROOT / name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    reference_tests()
    bearing = {
        p["id"]: p["projected_seat_area_mm2"]
        for p in json.loads((ROOT / "checks.json").read_text())
        if not p["errors"]
    }
    reference = {}
    with (ROOT.parent / "direct/load_cases.csv").open() as f:
        for r in csv.DictReader(f):
            key = (r["arm"], r["tool"])
            reference[key] = max(reference.get(key, 0), float(r["tension_per_screw_N"]))
    rows = []
    worst = []
    for a, t in itertools.product(
        [k for k in BY_ID if k.startswith("A")], [k for k in BY_ID if k.startswith("T")]
    ):
        K, area, total, vec = case(a, t, TOL)
        refined, _, tight, _ = case(a, t, TOL / 2)
        drift = abs(tight - total)
        maximum = 0
        for i, ch in enumerate("XYZ"):
            for sign in [1, -1]:
                force = sign * LOAD_KG * G * np.eye(3)[i]
                M = np.cross(COM_MM, force)
                n, pressure = closure(K, force, M)
                drift = max(drift, abs(n - closure(refined, force, M)[0]))
                assert n <= total + 1e-5
                tension = n / len(ANGLES)
                maximum = max(maximum, tension)
                rows.append(
                    dict(
                        arm=a,
                        tool=t,
                        gauge_only=int(t in LIMITS),
                        gravity=ch + ("+" if sign > 0 else "-"),
                        force_N=round(force[i], 6),
                        Mx_Nm=round(M[0] / 1000, 6),
                        My_Nm=round(M[1] / 1000, 6),
                        contact_area_mm2=round(area, 3),
                        closure_N=round(n, 3),
                        tension_per_screw_N=round(tension, 3),
                        face_peak_MPa=round(pressure, 5),
                        head_mean_MPa=round(tension / bearing[t], 4),
                        nut_mean_MPa=round(tension / bearing[a], 4),
                    )
                )
        assert drift < 1, (a, t, drift)
        worst.append(
            dict(
                arm=a,
                tool=t,
                gauge_only=int(t in LIMITS),
                R66_peak_axes_N=reference[a, t],
                E66_peak_axes_N=round(maximum, 3),
                E66_any_direction_N=round(total / len(ANGLES), 3),
                gx=round(vec[0], 6),
                gy=round(vec[1], 6),
                gz=round(vec[2], 6),
                refinement_delta_N=round(drift, 5),
            )
        )
    save("load_cases.csv", rows)
    save("comparison.csv", worst)
    print("A01/T02", worst[1])
    print(
        len(rows),
        "cases. Largest change in total closure",
        max(v["refinement_delta_N"] for v in worst),
        "N",
    )
    print(
        "Largest ideal bolt tension", max(worst, key=lambda r: r["E66_any_direction_N"])
    )


if __name__ == "__main__":
    main()
