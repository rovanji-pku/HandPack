"""Generate a clickable thumbnail index that works on github.com without JS."""

import json, html
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
BASE = "https://rovanji-pku.github.io/HandPack/"


def read(k):
    return json.loads((SITE / (k + ".json")).read_text(encoding="utf8"))


def destination(m, system, device, route):
    k = "arm" if m["side"] == "arm" else "hand"
    args = {
        k: m["slug"],
        k + "Mount": route["slug"],
        "view": "device" if device else "plate",
    }
    if system != "c05":
        args["system"] = system
    return html.escape(BASE + "?" + urlencode(args), quote=True)


def public():
    devices = read("devices")
    out = [
        "# Browse the hardware",
        "",
        "[Open the interactive library]("
        + BASE
        + "library.html) · [Pair an arm and a hand]("
        + BASE
        + ") · [C05](adapters/INDEX.md) · [E66](axial/INDEX.md) · [R66](direct/INDEX.md) · [S68](manual/INDEX.md)",
        "",
        "Select a thumbnail to rotate its reference model or plate. The links below each model open the corresponding mounting option. A series reference illustrates the product family. Read the fit label before using a part.",
        "",
        "[Automatic arms](#automatic-arms) · [Automatic tools](#automatic-tools) · [Axial arms](#axial-arms) · [Axial tools](#axial-tools) · [Round arms](#round-arms) · [Round tools](#round-tools) · [Manual arms](#manual-arms) · [Manual tools](#manual-tools)",
        "",
    ]
    for system in ["c05", "e66", "r66", "s68"]:
        db = read(system)
        for role in ["arm", "tool"]:
            heading = (
                {"c05": "Automatic", "e66": "Axial", "r66": "Round", "s68": "Manual"}[
                    system
                ]
                + " "
                + ("arms" if role == "arm" else "tools")
            )
            out += ["## " + heading, "", "<table>"]
            records = [r for r in db["models"] if r["side"] == role]
            for j in range(0, len(records), 4):
                out += ["<tr>"]
                for m in records[j : j + 4]:
                    key = m["slug"] if system == "c05" else m.get("equivalent")
                    possible = [d for d in devices if role + "-" + str(key) in d["ids"]]
                    if system != "c05" and m["slug"].endswith("2-3-l"):
                        possible = [v for v in possible if v.get("hand") == "L"]
                    dev = next(
                        (d for d in possible if d.get("hand") != "L"),
                        possible[0] if possible else None,
                    )
                    r = m["routes"][0]
                    part = r["family"]
                    graphic = (
                        ("device-" + dev["id"])
                        if dev
                        else (system + "-" + part if part else "")
                    )
                    thumb = (
                        "docs/thumbs/" + graphic + ".webp"
                        if graphic
                        else "docs/mark.svg"
                    )
                    if not (ROOT / thumb).is_file():
                        raise RuntimeError(thumb)
                    name = html.escape(m["brand"] + " " + m["model"])
                    href = destination(m, system, bool(dev), r)
                    category = (
                        (
                            "Sketch"
                            if dev.get("sketch")
                            else "Series" if dev["series"] else "Device"
                        )
                        if dev
                        else ("Plate" if part else "Pending")
                    )
                    if r["level"] == "GAUGE" and not dev:
                        category = "Gauge"
                    opts = []
                    for variant in m["routes"]:
                        label = variant["family"] or "Open note"
                        if variant["slug"] == "breakaway":
                            label += " · breakaway"
                        if variant.get("option"):
                            label += " + " + variant["option"]
                        if variant["level"] == "GAUGE":
                            label += " · gauge"
                        opts.append(
                            '<a href="'
                            + destination(m, system, False, variant)
                            + '">'
                            + html.escape(label)
                            + "</a>"
                        )
                    out += [
                        f'<td width="25%" align="center" valign="top"><a href="{href}"><img src="{thumb}" width="136" alt="{name}"><br><b>{name}</b></a><br><sub>{category} · '
                        + " / ".join(opts)
                        + "</sub></td>"
                    ]
                out.append("</tr>")
            out += ["</table>", "", "[Back to top](#browse-the-hardware)", ""]
    out += [
        "[Display mesh credits and terms]("
        + BASE
        + "models.html) · [What the checks cover](adapters/CHECKS.md)",
        "",
    ]
    (ROOT / "GALLERY.md").write_text("\n".join(out), encoding="utf8", newline="\n")


if __name__ == "__main__":
    public()
