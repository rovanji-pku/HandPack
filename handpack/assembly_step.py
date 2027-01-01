"""Hierarchical coloured STEP. Part definitions of the three stations are instanced, not per-hand forks."""

from .assemblies import *
from .trim import *
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as Str
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.TDataStd import TDataStd_Name
from OCP.BRep import BRep_Builder

COLS = {
    "teal": "136e70",
    "steel": "8193a2",
    "silver": "c4d5de",
    "slate": "3b4e63",
    "graph": "31475b",
    "amber": "e6932a",
    "red": "da5324",
    "gold": "eab13c",
    "dark": "152533",
    "glass": "293948",
    "pearl": "e1e7e7",
    "light": "74919a",
    "lightbar": "00ceb0",
    "adapter": "4b7690",
}


class Assembly:
    def __init__(self):
        self.doc = TDocStd_Document(Str("XmlXCAF"))
        self.s = XCAFDoc_DocumentTool.ShapeTool_s(self.doc.Main())
        self.c = XCAFDoc_DocumentTool.ColorTool_s(self.doc.Main())
        self.labels = {}

    def part(self, n, s, c):
        if n in self.labels:
            return self.labels[n]
        label = self.s.AddShape(s, False)
        TDataStd_Name.Set_s(label, Str(n))
        q = COLS.get(c, "8391a6")
        rgb = [(int(q[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4]]
        self.c.SetColor(
            label,
            Quantity_Color(*rgb, Quantity_TOC_RGB),
            XCAFDoc_ColorType.XCAFDoc_ColorSurf,
        )
        self.labels[n] = label
        return label

    def inst(self, par, label, x=0, y=0, z=0):
        tr = gp_Trsf()
        tr.SetTranslation(gp_Vec(x, y, z))
        return self.s.AddComponent(par, label, TopLoc_Location(tr))

    def group(self, n):
        lab = self.s.NewShape()
        TDataStd_Name.Set_s(lab, Str(n))
        return lab

    def write(self, path):
        self.s.UpdateAssemblies()
        wr = STEPCAFControl_Writer()
        wr.SetNameMode(True)
        wr.SetColorMode(True)
        assert wr.Transfer(self.doc)
        assert wr.Write(str(path)) == IFSelect_RetDone


def make():
    a = Assembly()
    root = a.group("HandPack C02-M / 3 port magazine")
    commonhead = common_parts()
    p = cassette()
    skin = covers()
    color = {q["name"]: q["color"] for q in commonhead + p + skin}
    color["S05_AftPanel"] = "pearl"

    def addgroup(n, d, default="steel"):
        k = a.group(n)
        for nm, shape in d.items():
            nmcode = nm
            if nm in (
                "R01_collar",
                "P01_plunger",
                "P03_spring",
                "D07_Fork",
                "D08_Puller",
                "D19_Eccentric",
                "D21_Nut",
            ):
                nmcode = n + "_" + nm
            a.inst(k, a.part(nmcode, shape, color.get(nm, default)))
        return k

    host = spine()
    aft = rear()
    h = addgroup("00 / backplane", {"D00_Spine": host, "S05_AftPanel": aft}, "graph")
    a.inst(root, h)
    # 12 piloted base spacers through service holes. Counterside must be fixed to a rigid host.
    spacer = cut(ycyl(6.10, 86, 125), ycyl(3.35, 85, 126))
    save(CAD / "trim/parts/S06_HostSpacer", spacer)
    sp = a.part("S06_HostSpacer", spacer, "steel")
    for x in BAYS:
        for dx in [-32, 32]:
            for z in [-38, 22]:
                a.inst(h, sp, x + dx, 0, z)
    left = addgroup("D / cassette coupled", at(p, True, False))
    both = addgroup("D / cassette parked", at(p, False, False))
    trim = addgroup("S / skin", shapes(skin))

    def tool(with_arm):
        d = assemble(commonhead, "locked" if with_arm else "open")
        return {
            q["name"]: d[q["name"]]
            for q in commonhead
            if q["group"] not in ("probes", "wrist", "iw", "pin")
        }

    fitted = addgroup("T / C02-M locked", tool(True))
    spare = addgroup("T / C02-M stored", tool(False))
    taken = tool(True)
    wrist = addgroup(
        "W / universal wrist",
        {n: s for n, s in assemble(commonhead, "locked").items() if n not in taken},
    )
    addon = addgroup("RM75-B / dedicated arm adapter", stage(prof("RM75B")), "adapter")
    for x, ID in zip(BAYS, ["PiPER_2F", "Dex3_1_R", "Wave_W01_R"]):
        group = a.group("Port " + str(BAYS.index(x) + 1))
        a.inst(root, group, x)
        isA = x == BAYS[0]
        if isA:
            a.inst(group, wrist, z=-0.05)
            a.inst(group, addon, z=-0.05)
        a.inst(group, left if isA else both)
        a.inst(group, trim)
        a.inst(group, fitted if isA else spare, z=-0.05)
        a.inst(
            group, addgroup("Interface / " + ID, stage(prof(ID)), "adapter"), z=-0.05
        )
    f = CAD / "HandPack_C02M.step"
    a.write(f)
    q = readstep(f)
    r = dict(
        parts=solids(q), bbox_mm=bbox(q).Get(), valid=BRepCheck_Analyzer(q).IsValid()
    )
    print(r)
    assert r["parts"] > 250 and r["valid"]
    (RES / "assembly.json").write_text(json.dumps(r, indent=2))


if __name__ == "__main__":
    make()
