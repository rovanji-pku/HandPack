"""Quantify torque transmitted by the actual shared height of the four face keys.
Linear tetrahedra on exported STEP. Integrate only the actual straight overlap.
A 1-key case includes a net transverse reaction in the clamped bolt patches.
"""

from .geometry import *
from . import statics as fe
import numpy as np
import math, sys


def polygon(n, keep):
    out = []
    for i, a in enumerate(n):
        b = n[(i + 1) % len(n)]
        aa, bb = keep(a), keep(b)
        if aa >= 0:
            out.append(a)
        if (aa < 0) != (bb < 0):
            out.append(a + aa / (aa - bb) * (b - a))
    return out


def weights(p, t, a, side, nom, outer=False):
    # Return surface integrals of the P1 basis. Clip triangles at both height limits.
    n = np.array([-sin(radians(a)), cos(radians(a)), 0.0])
    r = np.array([cos(radians(a)), sin(radians(a)), 0.0])
    tr = p[t]
    xy = tr.mean(1) @ r
    mask = (
        (np.max(np.abs(tr @ n - side * nom), axis=1) < 0.00005)
        & (xy < 20.26)
        & (xy > 10.74)
    )
    w = np.zeros(len(p))
    for f in t[mask]:
        pts = list(np.column_stack((p[f], np.eye(3))))
        for test in [
            lambda v: v[2] + K_HEIGHT - K_TIP_LEAD,
            lambda v: -K_CHAMFER - v[2],
            lambda v: v[:3] @ r - (17.70 if outer else KEY_R0),
            lambda v: KEY_R1 - v[:3] @ r,
        ]:
            pts = polygon(pts, test)
        for j in range(1, len(pts) - 1):
            A, B, C = pts[0], pts[j], pts[j + 1]
            area = 0.5 * np.linalg.norm(np.cross((B - A)[:3], (C - A)[:3]))
            w[f] += area * (A + B + C)[3:] / 3
    assert (
        abs(
            w.sum()
            - (KEY_R1 - (17.70 if outer else KEY_R0))
            * (K_HEIGHT - K_TIP_LEAD - K_CHAMFER)
        )
        < 1e-4
    ), (a, side, w.sum())
    return w, n


def keycases(name, p, t):
    first = name.startswith("W")
    x, y, z = p[t].mean(axis=1).T
    near = np.minimum.reduce(
        [np.hypot(x - x0, y - y0) for x0, y0 in [xy(R_BOLT, a) for a in BOLT]]
    )
    zfix = 9.0 if first else -5.88
    fix = np.unique(
        t[(np.max(abs(p[t][:, :, 2] - zfix), axis=1) < 0.0001) & (near < 5.8)]
    )
    assert len(fix) > 20
    for sign in (1, -1):
        for label, angles, outer in [
            ("all", KEYS, False),
            ("opposite", KEYS[:1] + KEYS[2:3], False),
            ("one", KEYS[:1], False),
            ("edge4", KEYS, True),
            ("edge1", KEYS[:1], True),
        ]:
            f = np.zeros_like(p)
            ar = 0
            for a in angles:
                w, n = weights(
                    p, t, a, sign, KEY_HALF if first else KEY_HALF + KEY_CLEAR, outer
                )
                f += w[:, None] * n[None, :]
                ar += w.sum()
            target = (-1 if first else 1) * sign * 16000.0
            f *= target / np.cross(p, f).sum(0)[2]
            assert abs(np.cross(p, f).sum(0)[2] - target) < 0.001
            yield name, label + ("+" if sign == 1 else "-"), fix, f, ar


if __name__ == "__main__":
    fe.cases = keycases
    fe.FE = RES / "fea" / "key"
    fe.FE.mkdir(parents=True, exist_ok=True)
    for h in [float(z) for z in sys.argv[1:]] or [1.3, 1.0, 0.80]:
        for k in ["W01_wrist", "T01_hub"]:
            fe.solve(k, h)
