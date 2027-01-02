"""Reference loads at the joint with ideal full-face contact.

Units are mm, N, MPa. These are equilibrium estimates for comparing R66
plates. No tightening torque, material limit or rated load is assigned.
"""

import csv, itertools, json, math
from functools import lru_cache
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from OCP.TopAbs import TopAbs_FACE, TopAbs_WIRE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.TopExp import TopExp_Explorer
from OCP.BRepTools import BRepTools, BRepTools_WireExplorer
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Plane
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from .parts import ROOT, SLOPE, ANGLES, BY_ID
from .build import read

LOAD_KG = 3.0
G = 9.80665
COM_MM = np.array([0.0, 0.0, -200.0])
TOL = 0.002


def polygonize(wire, deflection):
    pts = []
    ex = BRepTools_WireExplorer(wire)
    while ex.More():
        edge = ex.Current()
        curve = BRepAdaptor_Curve(edge)
        trace = GCPnts_QuasiUniformDeflection(curve, deflection)
        assert trace.IsDone()
        points = [trace.Value(i + 1).Coord() for i in range(trace.NbPoints())]
        if edge.Orientation() == TopAbs_REVERSED:
            points.reverse()
        if pts:
            assert math.dist(pts[-1], points[0]) < 1e-5, (pts[-1], points[0])
        pts.extend(points if not pts else points[1:])
        ex.Next()
    assert len(pts) > 2 and math.dist(pts[0], pts[-1]) < 1e-5
    return np.asarray(pts)[:-1, :2]


@lru_cache(None)
def datum(k, tol=TOL, loader=read):
    part = loader(k)
    ex = TopExp_Explorer(part, TopAbs_FACE)
    exact = 0.0
    loops = []
    while ex.More():
        face = TopoDS.Face_s(ex.Current())
        ex.Next()
        surf = BRepAdaptor_Surface(face)
        if surf.GetType() != GeomAbs_Plane:
            continue
        p = surf.Plane()
        if abs(p.Location().Z()) > 1e-6 or abs(p.Axis().Direction().Z()) < 0.999999999:
            continue
        outer = BRepTools.OuterWire_s(face)
        holes = []
        w = TopExp_Explorer(face, TopAbs_WIRE)
        while w.More():
            boundary = TopoDS.Wire_s(w.Current())
            if not outer.IsSame(boundary):
                holes.append(polygonize(boundary, tol))
            w.Next()
        q = Polygon(polygonize(outer, tol), holes)
        assert q.is_valid, (k, q)
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props, 1e-8)
        exact += abs(props.Mass())
        loops.append(q)
    seat = unary_union(loops)
    assert exact > 0 and abs(seat.area / exact - 1) < 0.001, (k, seat.area, exact)
    return seat


def integrate(loop):
    """Area and first and second polygon moments by Green's theorem."""
    p = np.asarray(loop.coords)
    x, y = p[:-1].T
    u, v = p[1:].T
    a = x * v - y * u
    area = a.sum() / 2
    mx = ((x + u) * a).sum() / 6
    my = ((y + v) * a).sum() / 6
    xx = ((x * x + x * u + u * u) * a).sum() / 12
    yy = ((y * y + y * v + v * v) * a).sum() / 12
    xy = ((2 * x * y + x * v + u * y + 2 * u * v) * a).sum() / 24
    return np.array([[area, mx, my], [mx, xx, xy], [my, xy, yy]])


def matrix(footprint):
    shapes = footprint.geoms if hasattr(footprint, "geoms") else [footprint]
    values = np.zeros((3, 3))
    for member in shapes:
        if not isinstance(member, Polygon):
            continue
        s = orient(member, sign=1.0)
        for loop in (s.exterior, *s.interiors):
            values += integrate(loop)
    assert (
        abs(values[0, 0] - footprint.area) < 1e-5
        and min(np.linalg.eigvalsh(values)) > 0
    )
    hull = np.asarray(footprint.convex_hull.exterior.coords)
    return values, np.column_stack([np.ones(len(hull)), hull])


def closure(basis, force, torque):
    """p(x,y) = a + b*x + c*y. Contact on the tool points toward -Z."""
    moments, vertices = basis
    piston = np.array([1.0, 0.0, 0.0])
    target = np.array([force[2], -torque[1], torque[0]])
    unit = np.linalg.solve(moments, piston)
    free = np.linalg.solve(moments, target)
    uniform = vertices @ unit
    assert np.min(uniform) > 0
    preload = max(0.0, np.max(-(vertices @ free) / uniform))
    solved = free + preload * unit
    pressure = vertices @ solved
    assert np.min(pressure) > -1.0e-8 and (
        preload < 1.0e-6 or np.min(pressure) < 1.0e-7
    )
    assert np.allclose(moments @ solved, target + preload * piston, atol=1.0e-7)
    return preload, max(0.0, float(np.max(pressure)))


def reference_tests():
    # Symmetric rectangle. Mean compression equals the peak linear bending stress at lift-off.
    b = matrix(box(-18, -10, 18, 10))
    assert np.allclose(np.diag(b[0]), [720, 720 * 18**2 / 3, 720 * 10**2 / 3])
    for axis, extent in [(0, 10), (1, 18)]:
        v = np.eye(3)[axis] * 1500
        for t in [v, -v]:
            n, _ = closure(b, np.zeros(3), t)
            assert abs(n - 3 * 1500 / extent) < 1.0e-7
    assert closure(b, [0, 0, -25], [0, 0, 0])[0] == 25
    assert closure(b, [0, 0, 25], [0, 0, 0])[0] == 0


def cases(arm, tool, bearing, tol=TOL):
    shape = datum(arm, tol).intersection(datum(tool, tol))
    basis = matrix(shape)
    for i, axis in enumerate("XYZ"):
        for sign in [1, -1]:
            force = LOAD_KG * G * sign * np.eye(3)[i]
            moment = np.cross(COM_MM, force)
            n, peak = closure(basis, force, moment)
            tension = n / (len(ANGLES) * math.sin(math.radians(SLOPE)))
            row = dict(
                arm=arm,
                tool=tool,
                gravity=axis + ("+" if sign > 0 else "-"),
                force_N=round(force[i], 6),
                Mx_Nm=round(moment[0] / 1000, 6),
                My_Nm=round(moment[1] / 1000, 6),
                contact_area_mm2=round(shape.area, 3),
                closure_N=round(n, 3),
                tension_per_screw_N=round(tension, 3),
                face_peak_MPa=round(peak, 5),
                head_mean_MPa=round(tension / bearing[tool], 4),
                nut_mean_MPa=round(tension / bearing[arm], 4),
            )
            yield row


def main():
    reference_tests()
    bearing = {
        p["id"]: p["projected_seat_area_mm2"]
        for p in json.loads((ROOT / "checks.json").read_text())
        if not p["errors"]
    }
    pairs = list(
        itertools.product(
            [x for x in BY_ID if x.startswith("A")],
            [x for x in BY_ID if x.startswith("T")],
        )
    )
    rows = [q for a, t in pairs for q in cases(a, t, bearing)]
    # Re-tessellate all faces at half the original contour tolerance.
    refined = [q for a, t in pairs for q in cases(a, t, bearing, TOL / 2)]
    drift = max(
        abs(r["closure_N"] - f["closure_N"]) for r, f in zip(rows, refined, strict=True)
    )
    assert drift < 1.0, drift
    print(len(rows), "signed cases. Max change at half deflection", drift, "N")
    with (ROOT / "load_cases.csv").open("w", newline="", encoding="utf8") as out:
        w = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        "Example",
        max(
            [r for r in rows if r["arm"] == "A01" and r["tool"] == "T02"],
            key=lambda q: q["closure_N"],
        ),
    )
    print("Peak", max(rows, key=lambda q: q["closure_N"]))


if __name__ == "__main__":
    main()
