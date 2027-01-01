"""Wrist dress pack planning in millimetres. Arm motion always from the offline RM75B inverse solution."""

from .scene import *
from functools import lru_cache
from scipy.interpolate import CubicSpline
import math

# Position of each hand-side soft saddle, in the manufacturer's link-local frame.
RADIUS = {2: 35.05, 4: 29.05, 6: 28.60}
TUBE = {2: 103.0, 4: 100.0, 6: 72.0}
PHI = {2: 91.0, 4: 112.0, 6: 44.0}
P_DIAM = 7.92
N_DIAM = 6.72
SEP = 9.2


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-9)


def directions(j):
    r = radians(PHI[j])
    normal = np.array([cos(r), 0.0, sin(r)])
    tangent = np.array([0.0, 1.0, 0.0])
    tape = np.cross(normal, tangent)
    return normal, tangent, tape


def saddle(j, height=None):
    n, t, u = directions(j)
    pos = n * (RADIUS[j] + 9.4) - t * (TUBE[j] if height is None else height)
    return np.column_stack([pos, t, u, n])


def boot():
    return np.array([[0, 0, 1, 0], [-55, 0, 0, -1], [25.5, 1, 0, 0]], float)


def base():
    # An anchored foot attached to the bench, not a wire running into the arm.
    return np.array([[-88.0, 0, 0, -1], [-373.0, 0, 1, 0], [-282.0, -1, 0, 0]], float)


@lru_cache(None)
def poses():
    a = json.load(open(PACKAGE / "evidence/poses/arm.json"))
    demo = json.load(open(PACKAGE / "evidence/poses/trace.json"))["frames"]
    assert len(a) == len(demo)
    M = {}
    for j in [0, 1, 2, 3, 4, 5, 6, 7]:
        M[j] = np.array([pose7(q[j]) for q in a])
    M["w"] = np.array([pose7(r[3:10]) for r in demo])
    return M


def guides(M):
    refs = []
    for g, u in [("w", boot()), (6, saddle(6)), (4, saddle(4)), (2, saddle(2))]:
        k = M[g][:, :3, :3] @ u
        k[:, :, 0] += M[g][:, :3, 3]
        refs.append(k)
    refs.append(np.repeat(base()[None, :, :], len(M[2]), axis=0))
    return np.stack(refs, axis=1)


def describe():
    M = poses()
    G = guides(M)
    for j in range(4):
        a, b = G[:, j], G[:, j + 1]
        span = b[:, :, 0] - a[:, :, 0]
        d = np.linalg.norm(span, axis=1)

        def angle(p, q):
            return np.rad2deg(np.arccos(np.clip((unit(p) * unit(q)).sum(-1), -1, 1)))

        print(
            j,
            [
                (round(r.min(), 1), round(r.max(), 1))
                for r in (
                    d,
                    angle(a[:, :, 1], span),
                    angle(b[:, :, 1], span),
                    angle(a[:, :, 2], b[:, :, 2]),
                )
            ],
        )
    for i in [120, 230, 590, 680, 1080, 1210]:
        print(i, G[i, :4, :, 0].round(1).tolist())


if __name__ == "__main__":
    describe()
