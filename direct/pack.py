"""Build R66 gallery data and downloadable part index from verified CAD."""

import sys, json, csv, math
from pathlib import Path
import numpy as np
from .build import *
from handpack.kernel import mesh as triangulate
from web.packing import SITE, asset, mesh

BASE = "https://rovanji-pku.github.io/HandPack/"


def shape(q, name, g, c):
    v, f = triangulate(q)
    return mesh(v, f, name, g, c)


def dims():
    return {r["id"]: r for r in json.loads((ROOT / "sizes.json").read_text())}


def encode_plates(data):
    files = {}
    for k, p in BY_ID.items():
        entries = [shape(read(k), k, "master", "arm" if k[0] == "A" else "ivory")]
        files[k] = asset("r66-" + k, entries)
        data[k]["faces"] = len(entries[0]["t"])
    hw = []
    for name, model in hardware().items():
        is_screw = name.startswith("M3")
        hw.append(
            shape(
                model,
                name,
                "bolt" if is_screw else "nut",
                "graph" if is_screw else "gold",
            )
        )
    files["bolts"] = asset("r66-bolts", hw)
    return files


def sample_assets(gallery):
    # Section the solids before tessellation so both cut surfaces are closed.
    # The real key is at 30°. The sample uses a local +X radial direction.
    def local(part):
        return offset(rot(part, -ANGLES[0]), x=-NUT_R)

    key = local(readstep(ROOT / "fit/R66_long_key.step"))
    receiver = local(readstep(ROOT / "fit/R66_long_pocket.step"))
    nut1 = local(hardware()["Square_1"])
    screw1 = local(hardware()["M3x8_1"])
    for cutaway in [True, False]:
        pieces = []
        for label, part, color in [
            ("key", key, "arm"),
            ("socket", receiver, "ivory"),
            ("nut", nut1, "gold"),
            ("screw", screw1, "graph"),
        ]:
            if cutaway and label in ("key", "socket"):
                part = check(clean(common(part, box(-20, 0, -15, 45, 22, 32))), label)
            pieces.append(shape(part, label, "sample", color))
        k = "section" if cutaway else "station"
        gallery["assets"][k] = asset("r66-" + k, pieces, 1000)
    gallery["station"] = dict(feed=FEED, lift=10, spread=20, withdraw=16)


def main():
    stat = dims()
    gallery = json.loads((SITE / "s68.json").read_text(encoding="utf8"))
    gallery["assets"] = encode_plates(stat)
    sample_assets(gallery)
    gallery.pop("ears", None)
    gallery["axes"] = list(ANGLES)
    gallery.update(
        slope=SLOPE,
        nutR=NUT_R,
        axisZ=Z_AXIS,
        pitch=0.5,
        threadTravel=round(LENGTH - GRIP, 3),
        withdraw=22,
    )
    families = gallery["families"]
    for k, f in families.items():
        p = BY_ID[k]
        r = stat[k]
        f.update(
            id=k,
            file=stem(p),
            key=k,
            cc=r["volume_cc"],
            triangles=r["triangles"],
            od=p["diameter"],
            clock=p["clock"],
            bed="device" if k[0] == "A" else "joint",
        )
        f["files"] = {
            "plate": "direct/cad/" + stem(p) + ".step",
            "stl": "direct/print/" + stem(p) + ".stl",
        }
        for key in ["points", "pins"]:
            if key not in f:
                continue
            q = []
            for x, y, *other in f[key]:
                cs, sn = xy(1, p["clock"])
                q.append([round(cs * x - sn * y, 5), round(cs * y + sn * x, 5), *other])
            f[key] = q
        if f.get("coords"):
            f["coords"] = f["points"]
        f["pattern"][2] = round(f["pattern"][2] + p["clock"], 5)
        if p["clock"]:
            f["layout"] = (
                f["layout"].split(" · ")[0] + " · " + f"{f['pattern'][2] % 360:g}°"
            )
    rows = []
    for m in gallery["models"]:
        for r in m["routes"]:
            p = BY_ID[r["family"]]
            r["note"] = p["note"]
            r["report"] = "direct/README.md"
            rows.append(
                dict(
                    device=r["label"],
                    side=m["side"],
                    route=r["slug"],
                    family=p["id"],
                    od_mm=p["diameter"],
                    native_rotation_deg=p["clock"],
                    panel_mm=p["height"],
                    scope=families[p["id"]].get("scope", ""),
                    step=families[p["id"]]["files"]["plate"],
                    stl=families[p["id"]]["files"]["stl"],
                    view=BASE
                    + "?system=r66&"
                    + ("arm" if m["side"] == "arm" else "hand")
                    + "="
                    + m["slug"]
                    + "&"
                    + ("arm" if m["side"] == "arm" else "hand")
                    + "Mount="
                    + r["slug"]
                    + "&view=plate",
                )
            )
    (SITE / "r66.json").write_text(
        json.dumps(gallery, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    with (ROOT / "models.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    out = [
        "# R66 circular interface index",
        "",
        "[Pair devices](https://rovanji-pku.github.io/HandPack/?system=r66) · [Assembly and hardware](README.md) · [Arms](#arms) · [Hands and grippers](#hands-and-grippers) · [CSV](models.csv)",
        "",
        "The rotation is applied to the device features about +Z relative to the S68 datum. Both parts in a pair must use R66. Do not reuse the square plates.",
        "",
    ]
    for side in ("arm", "tool"):
        out += [
            "## " + ("Arms" if side == "arm" else "Hands and grippers"),
            "",
            "| Device | Plate | OD | Native rotation | Files |",
            "| --- | --- | ---: | ---: | --- |",
        ]
        for row in rows:
            if row["side"] != side:
                continue
            q = row["family"]
            note = " · gauge" if row["scope"] or families[q]["mode"] == "gauge" else ""
            device = row["view"].replace("&view=plate", "&view=device")
            out.append(
                f"| **[{row['device']}]({device})** · [3D]({row['view']}) | {q}{note} | {row['od_mm']:g} | {row['native_rotation_deg']:g}° | [STEP]({row['step'][7:]}) · [STL]({row['stl'][7:]}) |"
            )
        out.append("")
    (ROOT / "INDEX.md").write_text("\n".join(out), encoding="utf8", newline="\n")
    print(len(families), "round plates,", len(rows), "mounting choices")


if __name__ == "__main__":
    main()
