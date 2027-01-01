"""Produce coherent centre lines for two sliding leads with a fixed length between terminations.
Link-mounted saddles retain the leads laterally. A passive service bow pays out near the base.
"""

from .loom import *
from scipy.spatial import cKDTree
import csv


def config():
    x = json.loads((PACKAGE / "hardware/route.json").read_text())
    # Add a small normal bow around the protruding side cap on link 4.
    x[19] = 10.50
    return x[:8], [x[8:12], x[12:17], x[17:22]]


def smoothstep(x):
    return x * x * (3.0 - 2.0 * x)


def routes(
    M, ns=49, delta=4.0, extra=-6.0, params=(0.43, 0.395), controls=None, lengths=None
):
    dc, par = config() if controls is None else controls
    F = frames(dc, M)
    curves = []
    dists = []
    for k, p in enumerate(par):
        pp, ang = runpair(F, M, k, p, ns)
        curves.append(pp)
        dists.append(np.stack([leng(pp[:, j]) for j in range(2)], axis=1))
    upper = np.sum(dists, axis=0)
    # One independent loop per jacket, bowed in the direction away from the base casting.
    # The axial stops are fixed and the intermediate saddles do not grip the leads.
    n = ns * 2 + 1
    t = np.linspace(0, 1, n)[None, :, None]
    direction = unit(-0.83 * np.array([1.0, 0.3, 0.0]) + 0.42 * F[3][:, 3])
    raw = hermite(F[3], F[4], params, direction * 18, n)
    basepair = twin(F[3], F[4], raw)[0]
    arcs = []
    for j in range(2):
        neutral = basepair[:, j]
        start = leng(neutral) + upper[:, j]
        L0 = start.max() + delta + extra * (j - 0.50) if lengths is None else lengths[j]
        low = np.zeros((len(M[2]), 1, 1))
        high = low + 180.0
        # quartic has zero tangential correction at both ends
        insert = direction[:, None] * 16 * (t * (1 - t)) ** 2
        for i in range(21):
            mid = 0.5 * (low + high)
            path = neutral + mid * insert
            inc = (leng(path) + upper[:, j] < L0)[:, None, None]
            low, high = np.where(inc, mid, low), np.where(inc, high, mid)
        arcs.append(path)
    curves.append(np.stack(arcs, axis=1))
    bundle = np.concatenate([s[:, :, :-1] for s in curves[:-1]] + [curves[-1]], axis=2)
    return bundle, np.cumsum(dists, axis=0)


def preview(n=12, ns=56, delta=4.0, extra=-6.0):
    M = subset(n)
    pair, stretch = routes(M, ns, delta, extra)
    for j, r in enumerate([3.96, 3.36]):
        P = pair[:, j]
        k = radii(P)
        v = leng(P)
        h = approx(P[:, -2 * ns - 1 :], M, 3)
        print(
            j,
            "R",
            round(k.min(), 2),
            np.unravel_index(k.argmin(), k.shape),
            "length",
            round(v.mean(), 2),
            round(np.ptp(v), 3),
            "bend max x",
            P[:, :, 0].min().round(2),
            "anchor slip",
            np.ptp(stretch[:, :, j], axis=1).round(2),
            "clear",
            h.min().round(2),
        )
    a, b = pair[:, 0], pair[:, 1]
    near = np.array([cKDTree(y).query(x)[0] for x, y in zip(a, b)])
    print(
        "gap", round(near.min() - 7.32, 3), np.unravel_index(near.argmin(), near.shape)
    )
    return pair


if __name__ == "__main__":
    preview()
