"""Package actual E66 plate outlines, centres and the single ear cutaway."""

import json
from .parts import *
from .build import readstep
from .gallery import plates, shape
from .catalogue import generate
from .driver import STAGE, THREAD, ENGAGE, short_key
from .access import method
from web.packing import SITE, asset
from direct.loads import polygonize
import numpy as np


def specimen(data):
    src = ROOT / "fit"
    shapes = {
        "key": readstep(src / "E66_pilot.step"),
        "socket": readstep(src / "E66_receiver.step"),
        "nut": nut(),
        "screw": screw(),
    }
    colors = {"key": "arm", "socket": "ivory", "nut": "gold", "screw": "graph"}
    for cutaway in (True, False):
        layer = "section" if cutaway else "station"
        items = []
        for name, value in shapes.items():
            if cutaway and name != "screw":
                value = check(clean(common(value, box(-25, 0, -14, 44, 24, 32))), name)
            items.append(shape(value, name, "sample", colors[name]))
        data["assets"][layer] = asset("e66-" + layer, items, 1000)
    data["station"] = dict(lift=9, spread=11, stage=round(STAGE, 4), withdraw=22)


def clocked(points, angle):
    cs, sn = xy(1, angle)
    return [
        [round(x * cs - y * sn, 6), round(x * sn + y * cs, 6), *extra]
        for x, y, *extra in points
    ]


def update(f, p, stats):
    k = p["id"]
    angle = p["clock"]
    f.update(
        id=k,
        key=k,
        clock=angle,
        file=stem(p),
        cc=stats["volume_cc"],
        triangles=stats["triangles"],
        base=p["diameter"],
        od=stats["outside_mm"],
        rise=stats["ear_rise_mm"],
        order=method(k),
        bed="device" if k[0] == "A" else "joint",
    )
    f.pop("waist", None)  # S68 corner-plate radius, unused on E66
    f["files"] = {
        "plate": "axial/cad/" + stem(p) + ".step",
        "stl": "axial/print/" + stem(p) + ".stl",
    }
    for key in ("points", "pins", "coords"):
        if key in f:
            f[key] = clocked(f[key], angle)
    for key in ("sections", "pads"):
        if key == "sections" and key in f:
            q = f[key]
            q["window"] = clocked(q["window"], angle)
            q["pads"] = [clocked(row, angle) for row in q["pads"]]
        if key == "pads" and key in f:
            f[key] = [clocked(row, angle) for row in f[key]]
    # Descriptions, 1:1 marks and angular ranges in this public data
    # all use the E66 assembly frame. Native recipes stay in manual/catalog.json.
    if "liners" in f:
        f["liners"]["angle"] = (f["liners"]["angle"] + angle) % 360
    if "cage" in f:
        cage = f["cage"]
        cage["inner_angles"] = [(a + angle) % 360 for a in cage["inner_angles"]]
        cage["outer"] = [[(a + angle) % 360, *size] for a, *size in cage["outer"]]
    if "arcs" in f.get("register", {}):
        f["register"]["arcs"] = [
            [(a + angle) % 360, span] for a, span in f["register"]["arcs"]
        ]
    if k in ("A01", "A09", "T01", "T07"):
        f["register"]["axialWindows"] = dict(
            angles=list(ANGLES), startRadius=27.96, width=7.68
        )
    if f.get("post"):
        f["post"]["arcs"] = [[(a + angle) % 360, span] for a, span in f["post"]["arcs"]]
    if f.get("drive"):
        f["drive"]["angles"] = [(a + angle) % 360 for a in f["drive"]["angles"]]
    f["pattern"][2] = round((f["pattern"][2] + angle) % 360, 6)
    if angle and "°" in f["layout"]:
        f["layout"] = f["layout"].split(" · ")[0] + f" · {f['pattern'][2]:g}°"
    f["summary"] = f["layout"]
    if k in ("T12", "T13"):
        direction = 30 if k == "T12" else 120
        old = "+X" if k == "T12" else "+Y"
        f["note"] = f["note"].replace("with " + old, f"at {direction}° from +X")
        f["zhManual"]["note"] = f["zhManual"]["note"].replace(
            "朝 " + old, f"朝 {direction}°"
        )
    if k == "T24":
        # The bare wrist datum starts at 30 degrees. The E66 feature
        # rotation is additional. Label both angles to match the 1:1 sheet.
        f["note"] = f["note"].replace(
            "Use the newly exposed 30° phase on Ø24.",
            "The first Ø24 bolt-circle hole moves from 30° on the bare wrist to 60° in the E66 frame.",
        )
        f["zhManual"]["note"] = f["zhManual"]["note"].replace(
            "孔距圆 Ø24，起始角 30°。",
            "孔距圆 Ø24。裸腕基准孔为 30°，在 E66 装配坐标中转至 60°。",
        )
    if k == "T30":
        f["note"] = (
            f["note"]
            .replace("at −X", "at 165° from +X")
            .replace("with the opening at −X", "at 165° from +X")
        )
        f["zhManual"]["note"] = (
            f["zhManual"]["note"]
            .replace("朝 −X", "朝 165°")
            .replace("±Y", "75° 与 255°")
        )
    if k in ("T05", "T06"):
        f["note"] += " Cable window at 105° from +X."
        f["zhManual"]["note"] += " 侧出口朝 105°。"


def main():
    data = json.loads((SITE / "s68.json").read_text(encoding="utf8"))
    sizes = {r["id"]: r for r in json.loads((ROOT / "sizes.json").read_text())}
    data.pop("ears", None)
    data.update(
        system="e66",
        axes=list(ANGLES),
        boltR=R,
        earR=EAR,
        pitch=PITCH,
        threadTravel=round(THREAD, 4),
        prestage=round(STAGE, 4),
        withdraw=22,
        assets=plates(),
    )
    specimen(data)
    data["assets"]["driver"] = asset(
        "e66-driver", [shape(short_key(), "Hex_key", "driver", "handle")], 500
    )
    data["driver"] = dict(
        headTop=round(HEAD_PLANE - HEAD_H, 4), engagement=ENGAGE, retract=1.85
    )
    data["contours"] = {}
    for d in sorted({p["diameter"] for p in PROFILES}):
        if d / 2 < R + EAR:
            data["contours"][str(d)] = np.round(
                polygonize(outline(d / 2, 1, 0), 0.004), 5
            ).tolist()
    for k, p in BY_ID.items():
        update(data["families"][k], p, sizes[k])
    for m in data["models"]:
        for r in m["routes"]:
            f = data["families"][r["family"]]
            r["note"] = f["note"]
            r["report"] = "axial/README.md"
    (SITE / "e66.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf8",
        newline="\n",
    )
    generate(True)


if __name__ == "__main__":
    main()
