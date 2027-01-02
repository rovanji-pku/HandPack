"""Visual M3 pitch detail for studio renders. The CAD keeps the smooth gauges."""

import numpy as np


def threaded_bolt(vertices, faces, center):
    """Cut a right-hand helix inside the nominal shank, preserving the head mesh.

    Input is the published mesh in assembly coordinates, in mm. The radial
    profile illustrates the thread travel. It is not a manufacturing model.
    """
    v = vertices - center
    h = -6.65
    pitch = 0.5
    keep = faces[np.max(v[faces, 2], axis=1) < h + 0.001].astype(int)
    ids, keep = np.unique(keep.ravel(), return_inverse=True)
    v = v[ids]
    root = v[(np.abs(v[:, 2] - h) < 0.001) & (np.linalg.norm(v[:, :2], axis=1) < 1.51)]
    root = np.unique(root, axis=0)
    a = np.arctan2(root[:, 1], root[:, 0])
    order = np.argsort(a)
    root, a = root[order], a[order]
    n = len(a)
    assert n > 60 and np.max(np.diff(a)) < 0.12
    # The start and end turn have a short runout and a conical lead.
    z = np.linspace(0.0, 16.0, 32 * 14 + 1)[:, None]
    phase = z / pitch - a[None, :] / (2.0 * np.pi)
    d = np.abs(phase - np.round(phase))
    depth = np.clip((d - 1 / 16) * pitch * np.sqrt(3), 0, 0.61343 * pitch)
    fade = np.clip((z - 0.40) / 0.55, 0, 1)
    radius = np.minimum(1.495 - depth * fade, 1.495 - np.maximum(0, z - 15.75))
    rings = np.stack(
        (radius * np.cos(a), radius * np.sin(a), np.broadcast_to(z + h, radius.shape)),
        axis=-1,
    )
    rings[0] = root
    i = np.arange(n * (len(z) - 1), dtype=int) + len(v)
    j = np.where((i - len(v) + 1) % n == 0, i + 1 - n, i + 1)
    end = len(v) + rings.size // 3
    tip = np.arange(end - n, end)
    v = np.vstack([v, rings.reshape(-1, 3), [0, 0, h + 16]])
    f = np.vstack(
        [
            keep.reshape(-1, 3),
            np.stack([i, j, i + n], axis=1),
            np.stack([i + n, j, j + n], axis=1),
            np.stack([tip, np.roll(tip, -1), np.full(n, end)], axis=1),
        ]
    )
    return v + center, f
