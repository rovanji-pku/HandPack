"""Face-pattern and backbone proof-envelope screening. Loads in N and Nmm about the coupling plane.
Rigid patch BC approximations; fixture reaction & transmitted moment are reconstructed, not imposed point loads.
"""

from .statics import *

from . import statics as fe
from .geometry import *

ARMSETS = [
    "M01_RM75B",
    "H01_A",
    "H01_B",
    "H01_C",
    "N01_PiPER_2F",
    "N02_Dex3_1_R",
    "N03_Wave_W01_R",
]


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
    tri = p[t]
    x, y, z = tri.mean(1).T
    A = 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    )
    Z = lambda h: abs(tri[:, :, 2] - h).max(1) < 0.0005

    def near(centres, r):
        return np.minimum.reduce([np.hypot(x - a, y - b) for a, b in centres]) < r

    base = [xy(17.75, a) for a in BOLT]
    pods = [xy(35.0, 22.5 + 45 * i) for i in range(8)]
    if name.startswith("M"):
        fixed = Z(19) & near([xy(24.5, 60 * i) for i in range(6)], 4.85)
        sel = Z(9) & near(base, 5.3)
        z1 = 9.0
    elif name.startswith("H"):
        fixed = Z(-9) & near(base, 5.0)
        sel = Z(-23.5) & near(pods, 4.6)
        z1 = -23.5
    else:
        j = int(name[2]) - 1
        z1 = -23.5 - END_H[j]
        holes = (
            [xy(13.5, 105 + 60 * i) for i in range(6)],
            [(x, y) for x in (-15, 15) for y in (-5, 5)],
            [xy(25, a) for a in BOLT],
        )[j]
        fixed = Z(-23.5) & near(pods, 4.50)
        sel = Z(z1) & near(holes, [3.65, 3.5, 5.6][j])
    fix = np.unique(t[fixed])
    assert len(fix) > 18
    weights = np.bincount(t[sel].ravel(), np.repeat(A[sel] / 3, 3), minlength=len(p))
    assert A[sel].sum() > 30
    # 4.2 kg at 200 mm from z=0 is conservative for each downstream plate.
    load = 4.2 * 9.81
    origin = [0.0, 0.0, z1]
    for ix, u in enumerate(np.eye(3)):
        for sg in [-1, 1]:
            F = u * load * sg
            M = np.cross(np.array([0.0, 0.0, -200.0 - z1]), F)
            f = react(p, t, weights, origin, F, M)
            yield name, "XYZ"[ix] + ("+" if sg == 1 else "-"), fix, f, A[sel].sum()
    for sg in [-1, 1]:
        f = react(p, t, weights, origin, [0, 0, -load], [0, 0, 8240 * sg])
        yield name, "twist" + str(sg), fix, f, A[sel].sum()


if __name__ == "__main__":
    fe.cases = face_cases
    for name in sys.argv[1:] or ARMSETS:
        for h in (2.0, 1.3):
            fe.solve(name, h)
