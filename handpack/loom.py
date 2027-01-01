"""Paired high-flex leads through compliant, sliding fairleads. Geometry in mm.
The wrist and fixed heel are terminated. The body ties grip the saddles, not the cable.
Each jacket has its own constant-length constraint and an independent base service bow.
"""

from .harness import *


def nrm(x):
    return np.linalg.norm(x, axis=-1)


def dot(x, y):
    return np.sum(x * y, axis=-1)


def dirs(j, ang, twist=0.0):
    p = radians(ang)
    n = np.array([cos(p), 0, sin(p)])
    w = np.array([-sin(p), 0, cos(p)])
    t = unit(np.array([0.0, 1.0, 0.0]) + w * twist)
    return n, t, np.cross(t, n)


def ent(j, deg, tw, dy=0.0):
    n, t, u = dirs(j, deg, tw)
    x = RADIUS[j] + 10.0
    return np.column_stack([n * x - [0, TUBE[j] + dy, 0], t, u, n])


def pitch(v):
    t = unit(np.array([v[0], v[1], 1.0]))
    n = unit(np.cross([1.0, 0, 0], t))
    return np.column_stack([[0.0, -55.0, 25.5], t, np.cross(t, n), n])


def foot():
    return np.column_stack(
        [[-109.0, -392.0, -284.0], [0.0, 0.0, -1.0], [0.60, 0.8, 0.0], [-0.8, 0.6, 0.0]]
    )


def frames(cfg, M):
    ret = []
    for j, ref in [
        ("w", pitch(cfg[:2])),
        (6, ent(6, *cfg[2:4])),
        (4, ent(4, *cfg[4:6])),
        (2, ent(2, *cfg[6:8])),
    ]:
        a = M[j][:, :3, :3] @ ref
        a[:, :, 0] += M[j][:, :3, 3]
        ret.append(a.transpose(0, 2, 1))
    ret.append(np.repeat(foot().T[None, :, :], len(ret[0]), axis=0))
    return ret


def anchors(F, x):
    return [
        np.stack((a[:, 0] + x * a[:, 2], a[:, 1], a[:, 2], a[:, 3]), axis=1) for a in F
    ]


def hermite(a, b, handles, bulge, n):
    # Cubic endpoint directions and quartic normal control.
    p = a[:, 0]
    q = b[:, 0]
    scale = nrm(q - p)[:, None]
    t = np.linspace(0.0, 1.0, n)[None, :, None]
    co = np.stack(
        (p, p + a[:, 1] * handles[0] * scale, q - b[:, 1] * handles[1] * scale, q),
        axis=1,
    )
    return (
        (1 - t) ** 3 * co[:, 0, None]
        + 3 * t * (1 - t) ** 2 * co[:, 1, None]
        + 3 * t * t * (1 - t) * co[:, 2, None]
        + t**3 * co[:, 3, None]
        + 16 * (t * (1 - t)) ** 2 * bulge[:, None, :]
    )


def radii(P):
    a, b = P[:, 1:-1] - P[:, :-2], P[:, 2:] - P[:, 1:-1]
    return nrm(a) * nrm(b) * nrm(a + b) / np.maximum(1.0e-9, 2.0 * nrm(np.cross(a, b)))


def leng(P):
    return nrm(np.diff(P, axis=1)).sum(1)


def guide_path(F, M, k, par, n=40):
    a, b = F[k : k + 2]
    if k == 0:
        d = par[2] * a[:, 3] + par[3] * a[:, 2]
    elif k == 1:
        d = par[2] * M[6][:, :3, 2] + par[3] * a[:, 1] + par[4] * b[:, 1]
    elif k == 2:
        d = (
            par[2] * unit(M[4][:, :3, 2] + M[2][:, :3, 2])
            - par[3] * M[4][:, :3, 0]
            + par[4] * b[:, 1]
        )
    else:
        d = par[2] * a[:, 3] + par[3] * a[:, 2] + par[4] * b[:, 1]
    return hermite(a, b, par, d, n)


def segdist(P, u, v):
    w = (v - u)[:, None]
    x = P - u[:, None]
    return nrm(
        x - np.clip(dot(x, w) / np.maximum(1.0e-8, dot(w, w)), 0, 1)[:, :, None] * w
    )


def model(M):
    A = [M[j][:, :3, 3] for j in [7, 6, 4, 2, 0]]
    return A


def approx(P, M, k):
    A = model(M)
    rr = [(0, 28.8), (1, 30.2), (2, 35.75), (3, 43)]
    inds = [[0, 1], [0, 1, 2], [0, 1, 2, 3], [1, 2, 3]][k]
    q = []
    for j in inds:
        q.append(segdist(P, A[j], A[j + 1]) - rr[j][1])
        if j > 0:
            q.append(nrm(P - A[j + 1][:, None]) - [29, 36, 42, 56][j])
    if k < 2:
        q.append(nrm(P - A[0][:, None]) - 37)
    if k == 3:
        q.append(segdist(P, A[4], A[4] + np.array([0, 0, 144])) - 60)
    return np.minimum.reduce(q)


DC = [-0.384, 0.493, 46.79, 0.291, 151.22, 0.426, 130.0, -0.12]
SP = [
    [0.327, 0.4105, 0.57, -0.303],
    [0.47625, 0.2276, 5.11, 5.72, 0.875],
    [0.38, 0.38, 30.0, 14.0, 2.0],
    [0.40, 0.33, 28.0, 0.0, 0.0],
]


def subset(d=20):
    return {k: a[::d] for k, a in poses().items()}


def score(cfg=DC, pars=SP, d=14):
    M = subset(d)
    for k, p in enumerate(pars):
        for j, x in enumerate([-4.6, 4.6]):
            F = anchors(frames(cfg, M), x)
            a = guide_path(F, M, k, p, 49)
            dr = approx(a, M, k)
            r = radii(a)
            l = leng(a)
            print(
                k,
                j,
                "clear %.2f" % (dr.min() - [3.96, 3.36][j]),
                np.unravel_index(dr.argmin(), dr.shape),
                "bend %.2f" % r.min(),
                np.unravel_index(r.argmin(), r.shape),
                "length",
                np.round([l.min(), l.max()], 1),
            )


def twin(a, b, p):
    # Bishop-like transport plus a residual twist across each free span.
    # The tangent defines a shared section. Both paths stay at fixed centre separation.
    tang = unit(np.gradient(p, axis=1, edge_order=2))
    tang[:, 0] = a[:, 1]
    tang[:, -1] = b[:, 1]
    u = a[:, 2, None, :]
    t = a[:, 1, None, :]
    ref = np.empty_like(p)
    ref[:, 0] = u[:, 0]
    for i in range(1, p.shape[1]):
        v = tang[:, i]
        w = tang[:, i - 1]
        prev = ref[:, i - 1]
        ref[:, i] = prev - (v + w) * (dot(prev, v) / (1.0 + dot(w, v)))[:, None]
    co = dot(ref[:, -1], b[:, 2])
    si = dot(np.cross(ref[:, -1], b[:, 2]), b[:, 1])
    ang = np.arctan2(si, co)
    z = np.diff(p, axis=1)
    lengths = np.cumsum(np.concatenate([np.zeros((len(p), 1)), nrm(z)], axis=1), axis=1)
    f = lengths / lengths[:, -1, None]
    t0 = f * f * (3.0 - 2.0 * f)
    twist = ang[:, None, None] * t0[:, :, None]
    n = ref * np.cos(twist) + np.cross(tang, ref) * np.sin(twist)
    return np.stack((p - SEP * 0.5 * n, p + SEP * 0.5 * n), axis=1), ang


def runpair(F, M, k, pars, n=40):
    return twin(F[k], F[k + 1], guide_path(F, M, k, pars, n))


def pairscore(M, cfg, pars):
    from scipy.spatial import cKDTree

    F = frames(cfg, M)
    for k, v in enumerate(pars):
        p, ang = runpair(F, M, k, v, 81)
        a, b = p[:, 0], p[:, 1]
        near = np.array([cKDTree(y).query(x)[0] for x, y in zip(a, b)])
        print(
            k,
            "pair",
            round(near.min(), 2),
            "clear",
            round(approx(a, M, k).min() - 3.96, 2),
            round(approx(b, M, k).min() - 3.36, 2),
            "r",
            round(radii(a).min(), 1),
            round(radii(b).min(), 1),
            "twist",
            np.round(np.degrees([ang.min(), ang.max()])),
            "L",
            np.round([leng(a).min(), leng(a).max()], 1),
            flush=True,
        )


if __name__ == "__main__":
    pairscore(subset(15), DC, SP)
