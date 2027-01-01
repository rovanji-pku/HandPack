"""Carrier matrices with unmodified measured simulation tracks. Millimetres."""

import numpy as np, json, math
from pathlib import Path
from .geometry import *
import base64

CACHE = VIEW / "assets.npz"


def quat(q):
    w, x, y, z = np.array(q) / np.linalg.norm(q)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def pose7(q):
    m = np.eye(4)
    m[:3, :3] = quat(q[3:7])
    m[:3, 3] = q[:3]
    return m


def off(x=0, y=0, z=0, a=0):
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    if a:
        s, c = sin(radians(a)), cos(radians(a))
        m[0, 0] = m[1, 1] = c
        m[0, 1] = -s
        m[1, 0] = s
    return m


def saved():
    return json.loads((VIEW / "items.json").read_text())


def physical(rows, others=None):
    # b=i: tool vector at 10 + 7 i, controls at 31 + 6 i
    r = rows
    M = {"w": pose7(r[3:10]), "back": np.eye(4)}
    # free-state pin tips project by 0.70 mm; effective length shortens when compressed
    comp = np.clip(r[50], 0.0, 0.70)
    stretch = np.diag([1.0, 1.0, 1.0 + (0.70 - comp) / 0.68, 1.0])
    M["probes"] = M["w"] @ off(z=0.68) @ stretch @ off(z=-0.68)
    for i in range(3):
        u = str(i)
        base = pose7(r[(10 + 7 * i) : (17 + 7 * i)])
        ang, dr, gate, det, zz, pull = r[(31 + i * 6) : (37 + i * 6)]
        M["t" + u] = base
        M["r" + u] = base @ off(z=zz, a=ang)
        M["p" + u] = base @ off(x=det)
        shift, dz = r[66 + i * 2 : 68 + i * 2] if len(r) >= 72 else (0.0, 0.0)
        R = off(x=BAYS[i] + shift, z=dz)
        M["anchor" + u] = off(x=BAYS[i])
        Z = off(x=BAYS[i], z=dz)
        M["slideZ" + u] = Z

        def span(A, ax, fixed, scale):
            S = np.eye(4)
            S[ax, ax] = scale
            S[ax, 3] = fixed * (1.0 - scale)
            return A @ S

        M["xp" + u] = span(Z, 0, 56, 1 - shift / 20)
        M["xm" + u] = span(Z, 0, -56, 1 + shift / 20)
        M["zs" + u] = span(M["anchor" + u], 2, -54, 1 + dz / 28)
        M["ztop" + u] = span(M["anchor" + u], 2, 15.04, 1 - max(0.0, dz - 0.14) / 2.9)
        M["zbot" + u] = span(M["anchor" + u], 2, -31.29, 1 - max(0.0, -dz - 2.4) / 2.89)
        M["bxp" + u] = span(Z, 0, 42.78, 1 - max(0.0, shift - 1.80) / 2.48)
        M["bxm" + u] = span(Z, 0, -42.78, 1 - max(0.0, -shift - 1.80) / 2.48)
        M["f" + u] = R
        M["d" + u] = R @ off(x=dr)
        M["g" + u] = R @ off(z=gate)
        M["l" + u] = R @ off(x=pull)
        # Right-hand screws spin opposite to nut translation. Angle plus measured cam follows motion record.
        spindle = -r[54 + 5 * i] if len(r) >= 66 else -dr * math.pi
        M["gR" + u] = R @ off(z=1000 * r[55 + 5 * i] if len(r) >= 66 else gate)
        h = np.eye(4)
        h[1:3, 1:3] = [[cos(spindle), -sin(spindle)], [sin(spindle), cos(spindle)]]
        M["lead" + u] = R @ off(0, 100, 1.15) @ h @ off(0, -100, -1.15)
        for ss, k in [(1, "R"), (-1, "L")]:
            for name, xx, dir in [("stem", 50, -1), ("motor", 64, 1)]:
                angle = (
                    math.degrees(r[(52 if k == "L" else 53) + i * 5])
                    if len(r) >= 66
                    else 360 * gate / 0.7
                )
                M[name + k + u] = (
                    R @ off(ss * xx, -30.3) @ off(a=dir * angle) @ off(-ss * xx, 30.3)
                )
        # derive the crank angle from shaft state included in the demo or invert the measured crosshead
        eccentric = math.asin(max(-0.99, min(0.99, (pull - 1.825) / 2.25)))
        if len(r) >= 66:
            eccentric = r[51 + i * 5]
        M["ecc" + u] = R @ off(63.10) @ off(a=math.degrees(eccentric)) @ off(-63.10)
        sc = off(x=54.03)
        sc[0, 0] = (6.06 - det) / 6.06
        M["s" + u] = base @ sc @ off(x=-54.03)
    if others:
        for i, A in enumerate(others):
            M["a" + str(i)] = pose7(A)
    return M
