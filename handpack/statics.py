"""Small-strain 3D tetrahedral (P1) linear elastic screen, N, mm, MPa.
No substitution for a joint/contact fatigue evaluation. Run python statics.py.
"""

from .geometry import *
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
import gmsh as gm
import csv, sys

FE = RES / "fea"
FE.mkdir(exist_ok=True)
CASES = ["W01_wrist", "R01_collar", "T01_hub", "T02_shoe"]


def meshpart(name, h):
    path = (
        CAD
        / ("dock" if name.startswith("D") else "coupler")
        / "parts"
        / (name + ".step")
    )
    if not path.is_file():
        path = CAD / "adapters" / (name + ".step")
    return meshfile(path, h)


def meshfile(path, h):
    """Mesh one STEP volume at the selected element size, in native units."""
    gm.initialize()
    gm.option.setNumber("General.Terminal", 0)
    gm.option.setNumber("General.NumThreads", 1)
    gm.model.add("part")
    gm.model.occ.importShapes(str(path))
    gm.model.occ.synchronize()
    for k, x in [
        ("MeshSizeMax", h),
        ("MeshSizeMin", 0.36 * h),
        ("MeshSizeFromCurvature", 11),
        ("Algorithm3D", 1),
        ("Optimize", 1),
        ("RandomSeed", 1234),
    ]:
        gm.option.setNumber("Mesh." + k, x)
    gm.model.mesh.generate(3)
    tags, p, _ = gm.model.mesh.getNodes()
    p = p.reshape(-1, 3)
    tr = gm.model.mesh.getElementsByType(2)[1]
    te = gm.model.mesh.getElementsByType(4)[1]
    gm.finalize()
    idx = np.zeros(int(max(tags)) + 1, dtype=np.int64)
    idx[tags] = np.arange(len(tags))
    used, inv = np.unique(idx[te], return_inverse=True)
    j = np.full(len(p), -1)
    j[used] = np.arange(len(used))
    tri = j[idx[tr]].reshape(-1, 3)
    assert tri.min() >= 0
    return p[used], tri, inv.reshape(-1, 4)


def elastic(E, nu):
    lam = nu * E / ((1 + nu) * (1 - 2 * nu))
    mu = E / (2 * (1 + nu))
    D = np.diag([2 * mu] * 3 + [mu] * 3)
    D[:3, :3] += lam
    return D


def bmatrix(q):
    d = q[:, 1:] - q[:, :1]
    vol = abs(np.linalg.det(d)) / 6
    G = np.linalg.inv(d).transpose(0, 2, 1)
    grad = np.concatenate((-G.sum(axis=1, keepdims=True), G), axis=1)
    B = np.zeros((len(d), 6, 12))
    for k in range(3):
        B[:, k, k::3] = grad[:, :, k]
    for k, (a, b) in enumerate([(0, 1), (1, 2), (2, 0)]):
        B[:, 3 + k, a::3] = grad[:, :, b]
        B[:, 3 + k, b::3] = grad[:, :, a]
    return B, vol


def stiff(pts, t, D):
    K = sp.csc_matrix((len(pts) * 3,) * 2)
    vols = []
    for start in range(0, len(t), 14000):
        e = t[start : start + 14000]
        B, v = bmatrix(pts[e])
        vols.extend(v.tolist())
        k = (B.transpose(0, 2, 1) @ D @ B) * v[:, None, None]
        ij = (3 * e[:, :, None] + np.arange(3)).reshape(-1, 12).astype(np.int32)
        K += sp.coo_matrix(
            (
                k.ravel(),
                (np.repeat(ij, 12, axis=1).ravel(), np.tile(ij, (1, 12)).ravel()),
            ),
            shape=K.shape,
        ).tocsc()
    assert min(vols) > 1.0e-9
    return K, np.asarray(vols)


def stress(pts, t, D, u):
    q = []
    for start in range(0, len(t), 14000):
        e = t[start : start + 14000]
        B, _ = bmatrix(pts[e])
        x, y, z, a, b, c = (D @ B @ u[e].reshape(-1, 12, 1))[:, :, 0].T
        q.extend(
            np.sqrt(
                0.5 * ((x - y) ** 2 + (y - z) ** 2 + (z - x) ** 2)
                + 3 * (a * a + b * b + c * c)
            ).tolist()
        )
    return np.array(q)


def wrap(a):
    return (a + 180) % 360 - 180


def cases(name, p, t):
    tri = p[t]
    x, y, z = tri.mean(axis=1).T
    r = np.hypot(x, y)
    theta = np.degrees(np.arctan2(y, x))
    A = 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
    )
    Z = lambda h: np.max(abs(tri[:, :, 2] - h), axis=1) < 0.0007
    Y = lambda h: np.max(abs(tri[:, :, 1] - h), axis=1) < 0.0007
    X = lambda h: np.max(abs(tri[:, :, 0] - h), axis=1) < 0.0007
    near = np.minimum.reduce(
        [np.hypot(x - x0, y - y0) for x0, y0 in [xy(R_BOLT, a) for a in BOLT]]
    )
    zones = []
    load = 750
    if name.startswith("W"):
        stay = Z(9) & (near < 6.0)
        zones = [
            (
                str(a),
                Z(3.65) & (r > 25) & (r < 29.2) & (abs(wrap(theta - a)) < 8),
                [0, 0, -load],
            )
            for a in TABS
        ]
    elif name.startswith("R"):
        stay = (
            Z(-3.02)
            & (r > 23)
            & (r < 29.8)
            & (abs((theta + STROKE + 60) % 120 - 60) < 9)
        )
        zones = [
            (
                str(a),
                Z(3.65) & (r > 25) & (r < 29.2) & (abs(wrap(theta + STROKE - a)) < 8),
                [0, 0, load],
            )
            for a in TABS
        ]
        zones.append(
            (
                "drive",
                (np.hypot(x - DX, y - DY) < 3.25)
                & (np.hypot(x - DX, y - DY) > 2.8)
                & (z > -0.8)
                & (z < 3.9)
                & (x > DX + 0.75),
                [-130, 0, 0],
            )
        )
    elif name.startswith("T01"):
        stay = Z(-5.88) & (near < 6)
        for a in TABS:
            zones.append(
                (
                    str(a),
                    Z(-2.98) & (r > 23.38) & (r < 29.8) & (abs(wrap(theta - a)) < 13.7),
                    [0, 0, load],
                )
            )
            zones.append(
                (str(a) + "_preload", Z(-1.52) & (abs(wrap(theta - a)) < 9), [0, 0, 82])
            )
    elif name.startswith("T02"):
        stay = Z(-9) & (near < 7)
        for sig in [-1, 1]:
            zones.append(
                (
                    str(sig) + "_shelf",
                    Z(-9) & (sig * x > 44) & (sig * x < 55) & (abs(y) < 23),
                    [0, 0, 275],
                )
            )
            zones.append(
                (
                    str(sig) + "_edge",
                    Z(-9) & (sig * x > 44) & (sig * x < 55) & (y > 10) & (y < 24),
                    [0, 0, 480],
                )
            )
            zones.append(
                (
                    str(sig) + "_keeper",
                    Z(-1.2) & (sig * x > 44) & (sig * x < 55) & (y < -10) & (y > -24),
                    [0, 0, -480],
                )
            )
    elif name.startswith("D03"):
        # end restrained in the screw carriage, bridge receives the transverse component
        stay = (
            (
                (abs(x - 46) < 0.1)
                | (abs(x - 54) < 0.1)
                | (abs(y + 32.95) < 0.1)
                | (abs(y + 27.65) < 0.1)
            )
            & (z > 24.1)
            & (z < 32)
        )
        zones = [
            ("capture", Z(-0.85) & (y > -23.5) & (y < -11.0), [0, 0, 480]),
            ("gate", Y(-27.3) & (z < -1.0), [0, -140, 0]),
        ]
    elif name.startswith("D07"):
        stay = (x * x < 62) & (y > 92) & (abs(z - 1.15) < 5.55)
        stay |= (y > 52) & (y < 74) & (abs(z - 1.15) < 2.61) & (abs(x) < 7.5)
        zones = [("drive", X(3.42) & (y > 38) & (y < 44), [130, 0, 0])]
    elif name.startswith("D"):
        stay = Y(78)
        zones = [
            ("seat", Z(-9.05) & (y < -12) & (y > -25), [0, 0, -480]),
            ("anti_lift", Z(-0.85) & (y > 9) & (y < 24), [0, 0, 480]),
            ("side", X(56.3) & (abs(y) < 16), [85, 0, 0]),
        ]
    else:
        raise KeyError(name)
    fix = np.unique(t[stay])
    assert len(fix) > 10, (name, "support", len(fix))
    for label, mask, F in zones:
        f = np.zeros_like(p)
        area = A[mask].sum()
        assert area > 2, (name, label, area)
        np.add.at(
            f,
            t[mask].ravel(),
            np.repeat(np.array(F)[None, :] * A[mask, None] / area / 3, 3, axis=0),
        )
        assert np.allclose(f.sum(axis=0), F)
        yield name, label, fix, f, area


def solve(part, h):
    aluminium = part not in CASES and not part.startswith(("D03", "D07"))
    E, nu, Sy = (71700, 0.33, 430) if aluminium else (196000, 0.28, 900)
    D = elastic(E, nu)
    p, tr, tt = meshpart(part, h)
    print(part, h, len(p), len(tt), flush=True)
    K, V = stiff(p, tt, D)
    fix = None
    ans = []
    vmax = 0
    best = None
    for name, label, fixed, f, area in cases(part, p, tr):
        if fix is None:
            fix = fixed
            select = np.ones(len(p), bool)
            select[fix] = False
            m = np.repeat(select, 3)
            try:
                import pypardiso

                mat = K[m, :][:, m].tocsr()
                mat.sort_indices()

                def solvefree(rhs):
                    return pypardiso.spsolve(mat, rhs)

            except (ImportError, OSError):
                solver = splu(
                    K[m, :][:, m], permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.001
                )
                solvefree = solver.solve
        assert np.array_equal(fix, fixed)
        u = np.zeros_like(p)
        u[select] = solvefree(f[select].ravel()).reshape(-1, 3)
        reaction = (K @ u.ravel() - f.ravel()).reshape(-1, 3)
        residual = np.linalg.norm(reaction[fix].sum(axis=0) + f.sum(axis=0))
        assert residual < 0.001
        vm = stress(p, tt, D, u)
        im = vm.argmax()
        idx = np.argsort(vm)
        pp = vm[idx[np.searchsorted(V[idx].cumsum(), 0.995 * V.sum())]]
        peak = float(vm[im])
        umax = float(np.linalg.norm(u, axis=1).max())
        ans.append(
            dict(
                part=part,
                h_mm=h,
                nodes=len(p),
                tets=len(tt),
                volume_mm3=round(V.sum(), 2),
                case=label,
                force_N=round(np.linalg.norm(f.sum(axis=0)), 2),
                patch_mm2=round(area, 2),
                max_um=round(1000 * umax, 3),
                peak_MPa=round(peak, 3),
                p995_MPa=round(pp, 3),
                Sy_assumed_MPa=Sy,
                SF_peak=round(Sy / peak, 3),
                residual_N=round(residual, 8),
                peak_xyz=",".join("%.2f" % s for s in p[tt[im]].mean(axis=0)),
            )
        )
        print(
            label,
            "peak",
            round(peak, 1),
            "p995",
            round(pp, 1),
            "SF",
            round(Sy / peak, 2),
            ans[-1]["peak_xyz"],
            flush=True,
        )
        if peak > vmax:
            best = (vm, u, label)
            vmax = peak
    with open(FE / (part + "_" + str(h) + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(ans[0].keys()))
        w.writeheader()
        w.writerows(ans)
    vm, u, label = best
    vmn = np.bincount(tt.ravel(), np.repeat(vm * V, 4)) / np.bincount(
        tt.ravel(), np.repeat(V, 4)
    )
    np.savez_compressed(
        FE / (part + "_" + str(h) + ".npz"), p=p, t=tr, val=vmn, u=u, label=label
    )
    return ans


if __name__ == "__main__":
    names = sys.argv[1:] or CASES + ["D01_Rail", "D03_GateR", "D07_Fork"]
    for h in [2.0, 1.3, 1.0]:
        for n in names:
            solve(n, h)
