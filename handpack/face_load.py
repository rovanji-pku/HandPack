"""Face-pattern and backbone proof-envelope screening. Loads in N and Nmm about the coupling plane.
Rigid patch BC approximations; fixture reaction & transmitted moment are reconstructed, not imposed point loads.
"""

from .statics import *
from .adapters import SPECS, holes, prof, padspec
from . import statics as fe
from .geometry import *

ARMSETS = ["RM75B", "PiPER_2F", "Dex3_1_R", "Wave_W01_R"]


def react(p, t, w, origin, F, M):
    sel = np.where(w > 0)[0]
    r = p[sel] - origin
    # Weighted minimum norm forces under six rigid body constraints.
    a = np.zeros((6, 3 * len(sel)))
    for k in range(3):
        unit = np.eye(3)[k]
        a[:3, k::3] = unit[:, None]
        a[3:, k::3] = np.cross(r, unit).T
    b = np.r_[F, M]
    W = np.repeat(w[sel], 3)
    f = np.zeros_like(p)
    f[sel] = ((W[:, None] * a.T) @ np.linalg.solve((a * W[None, :]) @ a.T, b)).reshape(
        -1, 3
    )
    assert np.allclose(f.sum(0), F, atol=0.001)
    assert np.allclose(np.cross(p - origin, f).sum(0), M, atol=0.001)
    return f


def face_cases(name, p, t):
    a = prof(name)
    sign = 1 if a["side"] == "arm" else -1
    H = padspec(a)[0]
    tri = p[t]
    x, y, z = tri.mean(1).T
    A = 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    )
    Z = lambda h: abs(tri[:, :, 2] - h).max(1) < 0.0005
    near = np.minimum.reduce([np.hypot(x - x0, y - y0) for x0, y0 in holes(a)])
    radius = a["M"] * 0.5 + 2.5
    anchor = Z(H * sign) & (near < radius)
    fix = np.unique(t[anchor])
    assert len(fix) > 18
    inb = np.minimum.reduce(
        [np.hypot(x - x0, y - y0) for x0, y0 in [xy(R_BOLT, a) for a in BOLT]]
    )
    sel = Z(0) & (inb < 5.25)
    weights = np.bincount(t[sel].ravel(), np.repeat(A[sel] / 3, 3), minlength=len(p))
    load = 4.0 * 9.81 * 2
    for ix, u in enumerate(np.eye(3)):
        for sg in [-1, 1]:
            F = u * load * sg
            M = np.cross(np.array([0.0, 0.0, -200.0 - sign * 9.0]), F)
            f = react(p, t, weights, [0, 0, 0], F, M)
            yield name, "XYZ"[ix] + ("+" if sg == 1 else "-"), fix, f, A[sel].sum()
    for sg in [-1, 1]:
        f = react(p, t, weights, [0, 0, 0], [0, 0, -load], [0, 0, 16000 * sg])
        yield name, "twist" + str(sg), fix, f, A[sel].sum()


def back_cases(name, p, t):
    tri = p[t]
    x, y, z = tri.mean(1).T
    A = 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    )
    Y = lambda h: abs(tri[:, :, 1] - h).max(1) < 0.0005
    # back mounting to flat rigid host via twelve M6 fasteners
    anchor = np.minimum.reduce(
        [
            np.hypot(x - B - sx * 32, z - z0)
            for B in BAYS
            for sx in (-1, 1)
            for z0 in (-38, 22)
        ]
    )
    fix = np.unique(t[Y(86) & (anchor < 8.0)])
    load = 5.5 * 2 * 9.81  # conservative for each dock including carrier and actuators
    for ix, u in enumerate(np.eye(3)):
        F = u * load
        f = np.zeros_like(p)
        ar = 0
        for xx in BAYS:
            near = np.minimum.reduce(
                [
                    np.hypot(x - xx - sx * 53.50, z - z0)
                    for sx in (-1, 1)
                    for z0 in (-20, -5, 10)
                ]
            )
            sel = Y(78) & (near < 8.0)
            weights = np.bincount(
                t[sel].ravel(), np.repeat(A[sel] / 3, 3), minlength=len(p)
            )
            f += react(p, t, weights, [xx, 78, 0], F, np.cross([0, -78, -200], F))
            ar += A[sel].sum()
        yield name, "XYZ"[ix], fix, f, ar


if __name__ == "__main__":
    for name in sys.argv[1:] or ARMSETS + ["D00_Spine"]:
        fe.cases = back_cases if name == "D00_Spine" else face_cases
        for h in [4.0, 2.7] if name == "D00_Spine" else [2.0, 1.3]:
            fe.solve(name, h)
