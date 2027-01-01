"""Original clearance illustration of the RY-H9. No OEM triangle data.

Only the overall open envelope is dimensioned here. The shape, pivot location,
pad profiles and travel sample are illustrative. There are no mounting holes.
"""

from packing import *
import trimesh as tm


def illustration():
    parts = []

    def emit(name, color, m, moving=False):
        parts.append(
            mesh(m.vertices, m.faces, name, "body", color, bone=0 if moving else -1)
        )

    def shell(name, points, color="ceramic", moving=False):
        pts = []
        for x, y, z, a, b, c in points:
            sphere = tm.creation.uv_sphere(count=[13, 20])
            pts.append(sphere.vertices * np.array([a, b, c]) + np.array([x, y, z]))
        emit(name, color, tm.convex.convex_hull(np.vstack(pts)), moving)

    def cyl(name, r, lo, hi, color, axis=False):
        m = tm.creation.cylinder(r, height=hi - lo, sections=56)
        if axis:
            m.apply_transform(
                tm.transformations.rotation_matrix(np.pi * 0.5, [1, 0, 0])
            )
            m.apply_translation([0, (lo + hi) / 2, 65.0])
        else:
            m.apply_translation([0, 0, (lo + hi) / 2])
        emit(name, color, m)

    cyl("envelope rim", 15, 0, 7, "dark")
    cyl("shoulder", 17, 6, 12, "sea")
    shell("fixed housing", [(0, 0, 13, 23, 32, 3), (0, 0, 66, 29.5, 41.5, 29.5)], "sea")
    for y in [-1, 1]:
        cyl("pivot cap", 26, y * 39.75 - 1.75, y * 39.75 + 1.75, "deep", True)
        cyl("pivot centre", 17, y * 41 - 0.36, y * 41 + 0.36, "sea", True)
    shell(
        "fixed jaw",
        [(-12, 0, 80, 12, 36, 11), (-11, 0, 122, 11, 35, 12), (9, 0, 148, 10, 35, 9)],
    )
    for i, y in enumerate([-30, -10, 10, 30]):
        z = 153.5 if abs(y) == 10 else 149
        shell(
            "finger " + str(i + 1),
            [
                (-7, y, 127, 9, 9.5, 11),
                (8, y, z - 4, 11, 9.5, 9),
                (25, y, z, 8, 9.5, 9),
            ],
        )
    shell("fixed pad", [(1, 0, 120, 4, 28, 10), (18, 0, 142, 4, 28, 5)], "deep")
    # This independent pivot is at Z=65 on the sketch, never used as a fit datum.
    shell(
        "moving jaw",
        [(13, 0, 0, 12, 12, 13), (56, 0, 7, 13, 11, 11), (79.5, 0, 32, 9, 10, 11)],
        "ceramic",
        True,
    )
    shell("tip", [(78, 0, 31, 9, 10.5, 12), (80, 0, 51, 8, 10, 7)], "ceramic", True)
    shell(
        "moving pad",
        [(41, 0, 16, 11, 9, 3), (53, 0, 17, 6, 9, 3), (71, 0, 38, 3, 9, 8)],
        "deep",
        True,
    )
    parts[0]["rig"] = [
        dict(
            name="Illustrative pivot",
            p=-1,
            at=[0, 0, 65],
            q=[0, 0, 0, 1],
            axis=[0, -1, 0],
            kind="revolute",
            moves=[0.0, 0.45],
        )
    ]
    v = np.vstack(
        [p["v"] + np.array([0, 0, 65 if p["bone"] == 0 else 0]) for p in parts]
    )
    dim = np.ptp(v, axis=0)
    assert np.max(abs(dim - [118, 83, 162.5])) < 0.4, dim
    return dict(
        id="h9-envelope",
        label="Ruiyan RY-H9 · envelope",
        vendor="drawing",
        series=False,
        sketch=True,
        view=[0.54, -1, 0.28],
        up=[0, 0, 1],
        moving=True,
        ids=["tool-ruiyan-ry-h9"],
        size=[118, 83, 162.5],
        source="https://www.ruirobot.cn/products/docs/hands/ry-h9/specifications/",
        asset=asset("device-h9-envelope", parts, 180),
    )


if __name__ == "__main__":
    dest = SITE / "devices.json"
    db = [r for r in json.loads(dest.read_text(encoding="utf8")) if not r.get("sketch")]
    db.append(illustration())
    dest.write_text(
        json.dumps(db, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print(db[-1])
