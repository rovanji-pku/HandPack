"""Generate the human-readable device map and the flat export from a single catalogue."""

from templates import ROOT, REG, summary, fmt, spec
from pathlib import Path
import json, csv, collections

CAT = ROOT / "catalog"
load = lambda p: json.loads(p.read_text(encoding="utf8"))
MODE = {"keep": "Retain", "direct": "Direct", "native": "Native", "hold": "Open"}


def data():
    models = load(CAT / "models.json")
    refs = {
        r["id"]: r
        for name in ["registrations", "mesh_registrations"]
        for r in load(CAT / (name + ".json"))
    }
    return models, refs


def folder(k):
    return "library/" + REG[k]["side"] + "s/" + k + "/"


def face(k):
    return load(ROOT / folder(k) / "validation.json")["assembly_face_z_mm"]


def link(a, b):
    return (
        "["
        + a
        + "]("
        + str(b).replace(" ", "%20").replace("(", "%28").replace(")", "%29")
        + ")"
    )


def make():
    models, refs = data()
    rows = []
    doc = [
        "# Device index",
        "",
        "[Adapter guide](README.md) · [Arms](#arms) · [Hands and grippers](#hands-and-grippers) · [Both configurations](ROUTES.md) · [Plate index](FAMILIES.md) · [CSV](models.csv)",
        "",
        "Select a device name for the online viewer or choose **3D** for its plate. Match the exact wrist, retained part and revision. A link in the plate column opens the component and its files. A model can have several options. The letters in a plate ID belong to C05. R66 and S68 use their own plate numbers.",
        "",
        "**STEP** and **MESH** indicate local model checks. **SURFACE**, **DRAWING**, **PROFILE** and **PATTERN** describe the available evidence. **GAUGE** means measurement only. **HOLD** has no released part. See the [check definitions](CHECKS.md).",
        "",
    ]
    compare = [
        "# Direct mount or original adapter?",
        "",
        "[Index](INDEX.md) · [All plates](FAMILIES.md) · [Assembly guide](ASSEMBLY.md)",
        "",
        "The two columns end at the same device datum where a reference offset is known. The figures measure how much length that side adds beyond the common wrist (arm) or the 14.5 mm carrier (tool). They include known factory offsets and shims. Projection inside a socket adds no length. A dash means the outer component or its seated pose still needs measurement. These nominal comparisons do not set screw length.",
        "",
        "| Device | Direct | Retain | Added reach, direct / retain | Nominal difference |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for side, head in [("arm", "Arms"), ("tool", "Hands and grippers")]:
        doc += [
            "## " + head,
            "",
            "| Device | Route | Plate | Basis | Installation note |",
            "| --- | --- | --- | --- | --- |",
        ]
        for m in models:
            if m["side"] != side:
                continue
            title = m["brand"] + " " + m["model"]
            variants = {}
            for v in m["routes"]:
                k = v["family"]
                op = v.get("option", "")
                links = [link("ref", m["source"])]
                if "source" in v and v["source"] != m["source"]:
                    links.append(link("model", v["source"]))
                if v["refs"]:
                    links.append(
                        link(
                            "data",
                            (
                                "catalog/registrations.json"
                                if v["level"] != "MESH"
                                else "catalog/mesh_registrations.json"
                            ),
                        )
                    )
                name = MODE[v["mode"]]
                param = "arm" if side == "arm" else "hand"
                tag = m["id"].split("-", 1)[1]
                mount = "breakaway" if v.get("ring") == "OEM breakaway" else v["mode"]
                if v.get("ring") == "Integral":
                    mount = "nested"
                    name = "Retain · integral"
                if v.get("ring") == "S63":
                    name = "Retain · S63"
                online = f"https://rovanji-pku.github.io/HandPack/?{param}={tag}&{param}Mount={mount}&view=device"
                entry = link(title, online)
                if k:
                    links.insert(
                        0, link("3D", online.replace("view=device", "view=plate"))
                    )
                route = (link(k, "FAMILIES.md#" + k.lower()) if k else "—") + (
                    " + " + op if op else ""
                )
                if v.get("ring") in ("OEM rigid", "OEM breakaway"):
                    name += " · " + v["ring"]
                note = v["note"].replace("|", "/")
                doc.append(
                    f"| **{entry}** | {name} | {route} | {v['level']} · {' '.join(links)} | {note} |"
                )
                delta = {"R50": 52, "S63": 7}.get(op, 0)
                reach = (
                    round(
                        (face(k) - 9 if side == "arm" else -face(k) - 23.5) + delta, 3
                    )
                    if k
                    else None
                )
                row = dict(
                    id=m["id"],
                    side=side,
                    brand=m["brand"],
                    brand_zh=m["zh"],
                    model=m["model"],
                    mode=v["mode"],
                    family=k,
                    option=op,
                    evidence=v["level"],
                    reference_ids=" ".join(v["refs"]),
                    part=v.get("ring", ""),
                    side_mm=reach,
                    factory_offset_mm=v.get("oem_mm"),
                    note=v["note"],
                    note_zh=v["note_zh"],
                    drawing_or_landing=m["source"],
                    location=m["locator"],
                    additional_reference=v.get("source", ""),
                    geometry_sources=" ".join(
                        dict.fromkeys(refs[id]["source"] for id in v["refs"])
                    ),
                )
                rows.append(row)
                if v["mode"] in ("direct", "keep"):
                    if v["mode"] == "keep":
                        reach = round(reach + v["oem_mm"], 3) if "oem_mm" in v else None
                    variants.setdefault(v["mode"], []).append(
                        (route + " · " + v["level"], reach, v.get("ring", ""))
                    )
            if set(variants) == {"direct", "keep"}:
                ((a, va, _),) = variants["direct"]
                for b, vb, extra in variants["keep"]:
                    diff = fmt(round(vb - va, 3)) + " mm" if vb is not None else "—"
                    compare.append(
                        f"| {title} {extra} | {a} | {b} | {fmt(va)} / {fmt(vb)if vb!=None else '—'} mm | {diff} |"
                    )
        doc.append("")
    (ROOT / "INDEX.md").write_text("\n".join(doc), encoding="utf8")
    (ROOT / "ROUTES.md").write_text("\n".join(compare) + "\n", encoding="utf8")
    with (ROOT / "models.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    page = [
        "# Plate index",
        "",
        "[Device index](INDEX.md) · [A4 gauge book](faces.pdf) · [Assembly](ASSEMBLY.md) · [Checks](CHECKS.md)",
        "",
        "Each folder contains the device plate, one side module, an interface sheet, a DXF datum map and the component list. A module stops at the C04 coupling. The meshes use millimetres in assembly coordinates.",
        "",
        "Arm plates  ·  "
        + " · ".join(link(k, "#" + k.lower()) for k in REG if k[0] == "A"),
        "",
        "Tool plates and gauges  ·  "
        + " · ".join(link(k, "#" + k.lower()) for k in REG if k[0] == "T"),
        "",
    ]
    for i, (k, s) in enumerate(REG.items(), 1):
        p = folder(k)
        run = [
            link(title, p + file)
            for title, file in [
                ("Plate STEP", "plate.step"),
                ("STL", "plate.stl"),
                ("Module STEP", "module.step"),
                ("1:1 SVG", "face.svg"),
                ("DXF", "face.dxf"),
                ("Parts", "parts.csv"),
            ]
        ]
        if (ROOT / "library/access" / (k + ".step")).exists():
            run.append(link("Driver gauges", "library/access/" + k + ".step"))
        models0 = ", ".join(
            dict.fromkeys(
                x["brand"] + " " + x["model"] for x in rows if x["family"] == k
            )
        )
        page += [
            "## " + k,
            "",
            f"**{s['name']}** · {summary(s)} · sheet {i}",
            "",
            " · ".join(run),
            "",
            models0,
            "",
            " ".join(spec(s)),
            "",
        ]
    (ROOT / "FAMILIES.md").write_text("\n".join(page), encoding="utf8")
    print(len(rows), "routes and holds", len(models), "models", len(REG), "families")


if __name__ == "__main__":
    make()
