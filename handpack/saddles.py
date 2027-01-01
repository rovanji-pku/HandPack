"""C04 split cable guides and moulded twin outlet. A band captures each saddle and
is restrained by its own locking tongue. Two separate bores permit longitudinal slip.
"""

from .kernel import *
from .route import (
    config,
    frames,
    poses,
    routes,
    ent,
    dirs,
    TUBE,
    RADIUS,
    SEP,
    pitch,
    foot,
)
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from functools import lru_cache
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from OCP.gp import gp_Ax2, gp_Circ
from OCP.TColgp import TColgp_HArray1OfPnt
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire

DRESS = CAD / "dress"
COLORS = ["power", "data"]


def matmove(s, R, p):
    M = np.column_stack([R, p])
    t = gp_Trsf()
    t.SetValues(*M.ravel().tolist())
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def saddle_cad(j):
    dc, _ = config()
    i = {2: 6, 4: 4, 6: 2}[j]
    r = RADIUS[j]
    h = TUBE[j]
    ref = ent(j, *dc[i : i + 2])
    pos, t, u, n = ref.T
    rot3 = np.stack((u, t, n), axis=1)

    def actual(s):
        return matmove(s, rot3, pos)

    p = []

    def add(n, g, ma, material="PA", desc=""):
        p.append(
            model_item(
                "L" + str(j) + "_" + n, check(g, n), "a" + str(j), ma, material, 1, desc
            )
        )

    sleeve = ycyl(r + 1.1, -h - 7.5, -h + 7.5)
    belt = ycyl(r + 2.13, -h - 4.0, -h + 4.0)
    add(
        "Liner",
        cut(sleeve, ycyl(r, -h - 8.0, -h + 8.0)),
        "rubber",
        "rubber",
        "Compliant sleeve on cylindrical shell",
    )
    add(
        "Band",
        cut(belt, ycyl(r + 1.1, -h - 7, -h + 7)),
        "belt",
        "PA",
        "8 mm reusable smooth strap",
    )
    # Clasp on an adjacent arc of the same strap. No tail traverses a moving joint.
    n2, t2, u2 = dirs(j, dc[i] + 52, 0.0)
    clasp = matmove(
        zone(0, 0, 12.2, 10.4, -0.9, 2.3, 1.3),
        np.stack((u2, t2, n2), axis=1),
        n2 * (r + 2.13) - [0, h, 0],
    )
    clasp = cut(clasp, ycyl(r + 2.13, -h - 8.0, -h + 8.0))
    add("Keeper", clasp, "graph")
    # Split saddle captured against the liner; belt passes through the base rather than crushing either jacket.
    s = zone(0, 0, 30.0, 11.2, -10.9, 6.2, 1.65)
    s = fillet(s, 0.7, lambda x, y, z: abs(z - 6.2) < 0.0001)
    for x, b in [(-SEP / 2, 4.62), (SEP / 2, 4.10)]:
        s = cut(s, ycyl(b, -6, 6, x, 0))
    for sign in (-1, 1):
        x = sign * 12.1
        s = cut(s, cyl(1.025, -6.65, 0.06, x, 0))
        s = cut(s, cyl(1.4, -0.01, 7.0, x, 0))
        s = cut(s, cyl(2.36, 3.90, 7.0, x, 0))
        screw = fuse(cyl(0.995, -6.10, 4.0, x, 0), cyl(2.15, 3.9, 5.88, x, 0))
        screw = cut(screw, offset(poly(1.04, 4.81, 6.0), x))
        add(
            "M25_" + ("a" if sign > 0 else "b"),
            actual(screw),
            "steel",
            "steel",
            "M2.5 by 10",
        )
    low = actual(common(s, box(-19, -10, -12, 38, 20, 12)))
    low = cut(low, ycyl(r + 1.10, -h - 20, -h + 20))
    low = cut(low, ycyl(r + 2.19, -h - 4.11, -h + 4.11))
    add("Saddle", low, "graph")
    add("Lid", actual(common(s, box(-19, -10, 0, 38, 20, 7))), "slate")
    return p


def boot_shape():
    dc, _ = config()
    start = np.array([0.0, -43.5, 14.0])
    end, T, u, n = pitch(dc[:2]).T
    b = start + [0, -10.0, 0]
    c = end - T * 9.0
    f = BRepOffsetAPI_ThruSections(True, False, 0.00001)
    for q in np.linspace(0, 1, 10):
        p = (
            start * (1 - q) ** 3
            + 3 * b * q * (1 - q) ** 2
            + 3 * c * q * q * (1 - q)
            + end * q**3
        )
        t = (b - start) * (1 - q) ** 2 + 2 * q * (c - b) * (1 - q) + (end - c) * q**2
        t = t / np.linalg.norm(t)
        z = np.cross([1, 0, 0], t)
        z /= np.linalg.norm(z)
        x = np.cross(t, z)
        outline = BRepBuilderAPI_MakePolygon()
        for xx, zz in [
            (-7.4, -5.4),
            (7.4, -5.4),
            (10.1, -2.7),
            (10.1, 2.7),
            (7.4, 5.4),
            (-7.4, 5.4),
            (-10.1, 2.7),
            (-10.1, -2.7),
        ]:
            outline.Add(P(*(p + x * xx + z * zz)))
        outline.Close()
        f.AddWire(outline.Wire())
    f.Build()
    return check(f.Shape(), "outlet")


def pedestal():
    x, y, z = foot()[:, 0]
    q = zone(x, y, 43, 38, -310.0, -290.0, 5.0)
    for dx, dy in [(-14, -11), (14, 11)]:
        q = cut(q, cyl(2.7, -311.0, -289.0, x + dx, y + dy))
        q = cut(q, cyl(4.15, -294.0, -289.0, x + dx, y + dy))
    q = fuse(q, zone(x, y, 25.0, 26.0, -291.0, -284.0, 4.0))
    return clean(q)


def pieces():
    p = sum([saddle_cad(j) for j in (2, 4, 6)], [])
    p.append(
        model_item(
            "M08_Backshell",
            boot_shape(),
            "w",
            "rubber",
            "envelope",
            1,
            "Pre-formed dual termination and strain relief, not a folded jacket",
        )
    )
    p.append(
        model_item(
            "M09_FeedFoot",
            pedestal(),
            "back",
            "graph",
            "7075",
            1,
            "Sealed inlet datum with outlet below the bench",
        )
    )
    return p


def cable_shape(v, r):
    arr = TColgp_HArray1OfPnt(1, len(v))
    for i, a in enumerate(v):
        arr.SetValue(i + 1, P(*a))
    op = GeomAPI_Interpolate(arr, False, 1.0e-6)
    op.Perform()
    b = op.Curve()
    g = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(b).Edge()).Wire()
    a = b.FirstParameter()
    arc = gp_Circ(gp_Ax2(b.Value(a), gp_Dir(b.DN(a, 1))), r)
    f = BRepBuilderAPI_MakeFace(
        BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(arc).Edge()).Wire()
    ).Face()
    return check(BRepOffsetAPI_MakePipe(g, f).Shape())


def create():
    p = pieces()
    checks = {}
    for g in ("a2", "a4", "a6"):
        d = [q for q in p if q["group"] == g]
        checks[g] = pair_check(shapes(d))
        print(g, checks[g], flush=True)
    (RES / "dress_hardware.json").write_text(json.dumps(checks, indent=1))
    DRESS.mkdir(exist_ok=True)
    for a in p:
        if a["mat"] != "envelope":
            save(DRESS / a["name"], a["shape"])
    import csv

    with (RES / "dress_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "notes"])
        w.writerows(row(z) for z in p)
    (VIEW / "dress.json").write_text(
        json.dumps(
            [dict(obj_parts([a])[0], link=a["group"]) for a in p], separators=(",", ":")
        )
    )


if __name__ == "__main__":
    create()
