"""Hierarchical coloured STEP. Part definitions of the three stations are instanced, not per-hand forks."""

from .cartridge import *
from .suspension import *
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


COLS.update(
    dict(
        adaptor="447895",
        power="e5543b",
        data="3b94e1",
        processor="26404c",
        board="0a765d",
        rubber="1a2931",
        native="52b7ad",
        copper="c77743",
    )
)


def serial(tag, records):
    return {tag + "_" + q["name"]: q["shape"] for q in records}


def generate():
    E_PL.mkdir(exist_ok=True)
    commonhead = common_parts()
    parts = {k: c04(k) for k in "MABC"}
    col = {a["name"]: a["color"] for a in commonhead}
    rows = []
    vi = []
    for k, v in parts.items():
        for a, j in zip(v, obj_parts(v)):
            n = j["n"]
            j["n"] = k + "_" + n
            j["link"] = "w" if k == "M" else "t" + str(TOOLS.index(k))
            col[j["n"]] = j["c"]
            vi.append(j)
            rows.append([k] + row(a))
            if n.startswith(
                (
                    "M01",
                    "M02",
                    "H01",
                    "H03",
                    "N0",
                    "B06",
                    "B04",
                    "B07",
                    "B09",
                    "M06",
                    "M07",
                    "H04",
                    "H05",
                    "wave_index",
                    "dex_dowel",
                )
            ):
                save(PLATES / n, a["shape"])
        write_step(E_PL / (k + "_module.step"), list(shapes(v).values()))
    (VIEW / "adapters.json").write_text(json.dumps(vi, separators=(",", ":")))
    with (RES / "module_bom.csv").open("w", encoding="utf-8-sig", newline="") as h:
        f = csv.writer(h)
        f.writerow(["type", "id", "group", "material", "qty", "cm3", "g", "notes"])
        f.writerows(rows)

    def ins(a, root, l, d, xyz=(0, 0, 0)):
        k = a.group(l)
        a.inst(root, k, *xyz)
        for n, s in d.items():
            a.inst(k, a.part(n, s, col.get(n.split("/")[-1], "steel")))
        return k

    def checkfile(fn, n):
        q = readstep(fn)
        v = dict(
            name=fn.stem,
            solids=solids(q),
            valid=BRepCheck_Analyzer(q).IsValid(),
            bbox_mm=[round(i, 3) for i in bbox(q).Get()],
        )
        print(v, flush=True)
        assert v["valid"] and v["solids"] == n
        return v

    arm = serial("M", parts["M"])
    D = assemble(commonhead)
    toolnames = [
        q["name"]
        for q in commonhead
        if q["group"] not in ("wrist", "iw", "probes", "pin")
    ]
    W = {k: s for k, s in D.items() if k not in toolnames}

    def base(locked):
        return {
            k: s
            for k, s in assemble(commonhead, "locked" if locked else "open").items()
            if k in toolnames
        }

    for k in "ABC":
        a = Assembly()
        root = a.group("C04 / RM75-B x " + AIDS[TOOLS.index(k)])
        detail = serial(k, parts[k])
        full = arm | D | detail
        ins(a, root, "01 fixed trunk and RM75-B", arm)
        ins(a, root, "02 drive face + mating sockets", D)
        ins(
            a,
            root,
            "03 adapter metalwork",
            {
                n: s
                for n, s in detail.items()
                if next(q["mat"] for q in parts[k] if k + "_" + q["name"] == n)
                != "envelope"
            },
        )
        ins(
            a,
            root,
            "04 space claims only",
            {
                n: s
                for n, s in detail.items()
                if next(q["mat"] for q in parts[k] if k + "_" + q["name"] == n)
                == "envelope"
            },
        )
        f = E_PL / ("RM75B_" + AIDS[TOOLS.index(k)] + ".step")
        a.write(f)
        r = pair_check(full, lambda p, q: p in D and q in D)
        r.update(checkfile(f, len(full)))
        print("fit", k, r["overlap"], flush=True)
        (RES / "fits" / ("locked_" + k + ".json")).write_text(json.dumps(r, indent=1))
    p = cassette()
    skin = covers()
    for q in p + skin:
        col[q["name"]] = q["color"]
    col["S05_AftPanel"] = "pearl"
    col["D00_Spine"] = "graph"
    a = Assembly()
    root = a.group("HandPack C04 / Exchange Station")
    flex = flex_parts()
    mount = mount_row()
    for item in flex + mount:
        col[item["name"]] = item["color"]
    aft = ins(a, root, "fixed station rail", shapes(mount))
    n = len(mount)
    for x, k in zip(BAYS, TOOLS):
        u = a.group("Port " + k)
        a.inst(root, u, x)
        port = at(p, k == "A", False) | shapes(skin) | shapes(flex)
        ins(a, u, "dock " + k, {k + "/" + m: h for m, h in port.items()})
        work = base(k == "A") | serial(k, parts[k])
        if k == "A":
            work.update(W | arm)
        ins(
            a, u, "wrist " + k, {k + "/" + m: h for m, h in work.items()}, (0, 0, -0.05)
        )
        n += len(port) + len(work)
    f = CAD / "HandPack_C04.step"
    a.write(f)
    (RES / "assembly.json").write_text(json.dumps(checkfile(f, n), indent=2))


if __name__ == "__main__":
    generate()
