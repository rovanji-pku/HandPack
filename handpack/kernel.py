import math, json, os, sys
from OCP.gp import gp_Pnt, gp_Ax1, gp_Dir, gp_Trsf, gp_Vec
from OCP.BRep import BRep_Tool, BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse, BRepAlgoAPI_Common
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeRevol,
    BRepPrimAPI_MakeCylinder,
)
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopoDS import TopoDS, TopoDS_Compound
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopLoc import TopLoc_Location
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.StlAPI import StlAPI_Writer
from OCP.STEPControl import STEPControl_Reader
from OCP.Interface import Interface_Static
from .geometry import *
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Tool
import numpy as np

P = gp_Pnt
AX = gp_Ax1(P(0, 0, 0), gp_Dir(0, 0, 1))
rad = math.radians


def offset(s, x=0, y=0, z=0):
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(x, y, z))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def rot(s, a):
    t = gp_Trsf()
    t.SetRotation(AX, rad(a))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def cut(a, b):
    return BRepAlgoAPI_Cut(a, b).Shape()


def fuse(a, b):
    return BRepAlgoAPI_Fuse(a, b).Shape()


def common(a, b):
    return BRepAlgoAPI_Common(a, b).Shape()


def box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(P(x, y, z), dx, dy, dz).Shape()


def cyl(r, z1, z2, x=0, y=0):
    return offset(BRepPrimAPI_MakeCylinder(r, z2 - z1).Shape(), x, y, z1)


def rev(points, sweep=360):
    poly = BRepBuilderAPI_MakePolygon()
    for r, z in points:
        poly.Add(P(r, 0, z))
    poly.Close()
    face = BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    return BRepPrimAPI_MakeRevol(face, AX, rad(sweep), True).Shape()


def sector(r1, r2, z1, z2, mid, da):
    return rot(rev([(r1, z1), (r2, z1), (r2, z2), (r1, z2)], 2 * da), mid - da)


def compound(shapes):
    b = BRep_Builder()
    c = TopoDS_Compound()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def volume(s):
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, p)
    return abs(p.Mass())


def solids(s):
    a = TopExp_Explorer(s, TopAbs_SOLID)
    n = 0
    while a.More():
        n += 1
        a.Next()
    return n


def xy(r, a):
    return r * math.cos(rad(a)), r * math.sin(rad(a))


def drill(s, r, angles, tool):
    for a in angles:
        s = cut(s, offset(tool, *xy(r, a)))
    return s


def write_step(fn, shapes):
    fn = str(fn)
    wr = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    for s in shapes:
        wr.Transfer(s, STEPControl_AsIs)
    assert wr.Write(fn) == IFSelect_RetDone


def bbox(s):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, b)
    return b


def mesh(s):
    if not solids(s):
        return [], []
    BRepMesh_IncrementalMesh(s, 0.038, False, 0.16, True).Perform()
    f = TopExp_Explorer(s, TopAbs_FACE)
    verts = []
    faces = []
    while f.More():
        fc = TopoDS.Face_s(f.Current())
        loc = TopLoc_Location()
        tr = BRep_Tool.Triangulation_s(fc, loc)
        if tr:
            idx = len(verts) // 3 - 1
            for j in range(1, tr.NbNodes() + 1):
                p = tr.Node(j).Transformed(loc.Transformation())
                verts.extend(round(k, 5) for k in [p.X(), p.Y(), p.Z()])
            for j in range(1, tr.NbTriangles() + 1):
                a, b, c = tr.Triangle(j).Get()
                if fc.Orientation() == TopAbs_REVERSED:
                    b, c = c, b
                faces.extend((idx + a, idx + b, idx + c))
        f.Next()
    return verts, faces


def extrude(points, v):
    w = BRepBuilderAPI_MakePolygon()
    for p in points:
        w.Add(P(*p))
    w.Close()
    return BRepPrimAPI_MakePrism(
        BRepBuilderAPI_MakeFace(w.Wire()).Face(), gp_Vec(*v)
    ).Shape()


def prism(pts, z0, z1):
    return extrude([(x, y, z0) for x, y in pts], (0, 0, z1 - z0))


def tile(x, y, z, wx, wy, h):
    return box(x - wx / 2, y - wy / 2, z - h / 2, wx, wy, h)


def turn(s, axis, a, origin=(0, 0, 0)):
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(P(*origin), gp_Dir(*axis)), rad(a))
    return BRepBuilderAPI_Transform(s, t, True).Shape()


def xcyl(r, x1, x2, y=0, z=0):
    return offset(turn(cyl(r, x1, x2), (0, 1, 0), 90), 0, y, z)


def ycyl(r, y1, y2, x=0, z=0):
    return offset(turn(cyl(r, y1, y2), (1, 0, 0), -90), x, 0, z)


def clean(s):
    u = ShapeUpgrade_UnifySameDomain(s, True, True, True)
    u.Build()
    return u.Shape()


def poly(r, z0, z1, n=6):
    return prism([xy(r, 360 * i / n) for i in range(n)], z0, z1)


def fillet(s, r, match):
    b = BRepFilletAPI_MakeFillet(s)
    e = TopExp_Explorer(s, TopAbs_EDGE)
    found = 0
    while e.More():
        edge = TopoDS.Edge_s(e.Current())
        curve = BRepAdaptor_Curve(edge)
        c = curve.Value((curve.FirstParameter() + curve.LastParameter()) / 2)
        if match(*c.Coord()):
            b.Add(r, edge)
            found += 1
        e.Next()
    if found:
        try:
            b.Build()
            if b.IsDone() and BRepCheck_Analyzer(b.Shape()).IsValid():
                return b.Shape()
        except Exception:
            pass
        print("fillet not applied", r, found)
    return s


def check(s, id="part", one=True):
    if not (
        BRepCheck_Analyzer(s).IsValid()
        and ((not one) or solids(s) == 1)
        and volume(s) > 0
    ):
        raise AssertionError("bad BREP " + id + " count " + str(solids(s)))
    return s


def stl(path, s):
    BRepMesh_IncrementalMesh(s, 0.022, False, 0.115, True).Perform()
    w = StlAPI_Writer()
    w.ASCIIMode = False
    assert w.Write(s, str(path)), path
    # Binary STL uses float32. Coincident fillet vertices may produce collapsed triangles.
    # Drop only zero-area faces and verify signed volume rather than patching real holes.
    import trimesh

    m = trimesh.load(path, force="mesh", process=True)
    if not m.is_volume:
        initial = m.volume
        keep = m.area_faces > 0
        assert (~keep).any(), str(path)
        m.update_faces(keep)
        m.remove_unreferenced_vertices()
        assert m.is_volume and math.isclose(m.volume, initial, rel_tol=1.0e-9)
        m.export(path)
        assert trimesh.load(path, force="mesh", process=True).is_volume


def save(path, s):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    check(s, path.name)
    write_step(path.with_suffix(".step"), [s])
    stl(path.with_suffix(".stl"), s)


def readstep(path):
    r = STEPControl_Reader()
    assert r.ReadFile(str(path)) == IFSelect_RetDone
    r.TransferRoots()
    return r.OneShape()


def pair_check(d, exempt=lambda a, b: False, eps=1e-5):
    bad = []
    keys = list(d.keys())
    boxes = {n: bbox(s) for n, s in d.items()}
    pairs = 0
    for i, n in enumerate(keys):
        for p in keys[:i]:
            if boxes[n].IsOut(boxes[p]) or exempt(n, p):
                continue
            v = volume(common(d[n], d[p]))
            pairs += 1
            if v > eps:
                bad.append([p, n, round(v, 7)])
    return dict(solids=len(d), candidate_pairs=pairs, overlap=bad)


def zone(x, y, w, h, z0, z1, c=1):
    return offset(
        prism(
            [
                (-w / 2 + c, -h / 2),
                (w / 2 - c, -h / 2),
                (w / 2, -h / 2 + c),
                (w / 2, h / 2 - c),
                (w / 2 - c, h / 2),
                (-w / 2 + c, h / 2),
                (-w / 2, h / 2 - c),
                (-w / 2, -h / 2 + c),
            ],
            z0,
            z1,
        ),
        x,
        y,
    )


def model_item(name, shape, group="fix", color="steel", mat="17-4", qty=1, desc=""):
    return dict(
        name=name, shape=shape, group=group, color=color, mat=mat, qty=qty, desc=desc
    )


DENSITY = {
    "17-4": 7.75,
    "7075": 2.81,
    "steel": 7.85,
    "Cu": 8.9,
    "POM": 1.41,
    "PEEK": 1.31,
    "6061": 2.70,
    "PA": 1.15,
    "SS": 7.9,
    "rubber": 1.2,
    "envelope": 0,
    "316": 8,
}


def row(p):
    v = volume(p["shape"]) / 1000
    return [
        p["name"],
        p["group"],
        p["mat"],
        p["qty"],
        round(v, 3),
        round(v * DENSITY[p["mat"]], 2),
        p["desc"],
    ]


def shapes(parts):
    return {p["name"]: p["shape"] for p in parts}


def obj(s):
    v, t = mesh(s)
    return {"v": v, "t": t}


def obj_parts(parts):
    return [
        dict(n=p["name"], g=p["group"], c=p["color"], **obj(p["shape"])) for p in parts
    ]


def write_parts(parts, dir):
    dir.mkdir(exist_ok=True, parents=True)
    for p in parts:
        if p["name"].startswith(("A", "T", "W", "R", "S", "C", "P", "D")):
            save(dir / p["name"], p["shape"])
