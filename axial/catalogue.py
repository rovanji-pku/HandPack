"""E66 model index. One row for each existing device and mounting state."""

import csv, json
from .parts import BY_ID, ROOT, stem
from .access import method


def generate(online=False):
    refs = json.loads((ROOT.parent / "docs/s68.json").read_text(encoding="utf8"))
    dims = {x["id"]: x for x in json.loads((ROOT / "sizes.json").read_text())}
    rows = []
    top = [
        "# E66 · Device index",
        "",
        "[Assembly order](README.md#assembly-order) · [Arms](#arms) · [Hands and grippers](#hands-and-grippers) · [CSV](models.csv)",
        "",
        "Select the mounting state first. Each row uses the same four Ø65 bolt-circle locations. Rotation is applied to the native features about +Z from the S68 datum. Envelope is the maximum centred diameter including the ears, in mm. Evidence describes the device face. A drawing or hole pattern alone cannot establish fit. Check [device clearances](references.csv) and [assembly access](access.csv) separately.",
        "",
    ]
    if online:
        top[2] = (
            "[Interactive E66 pair](https://rovanji-pku.github.io/HandPack/?system=e66&gap=70) · "
            + top[2]
        )
    for side, title, param in [
        ("arm", "Arms", "arm"),
        ("tool", "Hands and grippers", "hand"),
    ]:
        top += [
            "## " + title,
            "",
            "| Device | E66 | Envelope | Rotation | Order | Evidence | Files |",
            "| --- | --- | ---: | ---: | --- | --- | --- |",
        ]
        for m in refs["models"]:
            if m["side"] != side:
                continue
            for r in m["routes"]:
                k = r["family"]
                p = BY_ID[k]
                stats = dims[k]
                link = f"https://rovanji-pku.github.io/HandPack/?system=e66&{param}={m['slug']}&{param}Mount={r['slug']}"
                plate = "cad/" + stem(p) + ".step"
                sample = "print/" + stem(p) + ".stl"
                row = dict(
                    device=r["label"],
                    side=side,
                    route=r["slug"],
                    plate=k,
                    envelope_mm=stats["outside_mm"],
                    base_od_mm=p["diameter"],
                    ear_rise_mm=stats["ear_rise_mm"],
                    native_rotation_deg=p["clock"],
                    order=method(k),
                    check=r["basis"],
                    restriction=refs["families"][k].get("scope", ""),
                    step="axial/" + plate,
                    stl="axial/" + sample,
                )
                if online:
                    row["view"] = link + "&view=plate"
                rows.append(row)
                name = r["label"]
                if online:
                    name = (
                        "["
                        + name
                        + "]("
                        + link
                        + "&view=device) · [3D]("
                        + row["view"]
                        + ")"
                    )
                top.append(
                    f"| **{name}** | {k} | {row['envelope_mm']:g} | {p['clock']:g}° | {row['order']} | {row['check']} | [STEP]({plate}) · [STL]({sample}) |"
                )
        top.append("")
    assert set(BY_ID) == {r["plate"] for r in rows}
    with (ROOT / "models.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / "INDEX.md").write_text("\n".join(top), encoding="utf8", newline="\n")
    print(len(rows), "E66 mount choices")


if __name__ == "__main__":
    generate(True)
