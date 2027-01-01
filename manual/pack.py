"""Prepare local browser data from the released STEP files."""

import re
import base64
import csv
import gzip
import json
import numpy as np
from handpack.kernel import mesh, readstep
from handpack.ring_support import outlines, palm_outlines
from .parts import ROOT, PROFILES, EARS, hardware, positions, height, NUT
from .coverage import evidence, LIMITS


def encode(s):
    v, f = mesh(s)
    assert max(f) < 65536 and max(map(abs, v)) < 65
    b = lambda a: base64.b64encode(a.tobytes()).decode("ascii")
    return [
        b(np.round(np.asarray(v) * 500).astype("<i2")),
        b(np.asarray(f, dtype="<u2")),
    ]


def describe(p):
    m = p["m"]
    n = p["pattern"][1]
    if p["mode"] == "gauge":
        return "Profile gauge only · no retention hardware"
    if "post" in p:
        if p["id"] == "T31":
            return "4 × M3 radial · axis 3.5 mm from the lip"
        return f"{n} × M4 radial · axis 3.5 mm from the floor"
    if "drive" in p:
        mnt = "metal nuts in post" if "pocket" in p["drive"] else "into factory taps"
        axis = p["drive"]["z"] - p.get("spigot", [0, 0])[1]
        return f"{n} × M{m} radial · {mnt} · axis {axis:g} mm from seat"
    if p["mode"] == "radial":
        return "4 × M3 × 8 radial · 2.4 mm nominal entry"
    if p["mode"] == "nut":
        af, h = NUT[m]
        gap = p.get("nut_setback", 0.6)
        return (
            f"{n} × M{m} through OEM + nuts · {af} AF × {h:g} mm · {gap:g} mm setback"
        )
    grip = height(p) + p.get("spigot", [0, 0])[1] - m - 0.5
    return f"{n} × M{m} socket head · {grip:g} mm grip to device plane"


def main():
    sizes = json.loads((ROOT / "sizes.json").read_text())
    profiles = []
    for p, info in zip(PROFILES, sizes[: len(PROFILES)], strict=True):
        assert info["id"] == p["id"]
        profiles.append(
            dict(
                p,
                **{k: v for k, v in info.items() if k != "id"},
                fix=describe(p),
                points=positions(p),
                scope=LIMITS.get(p["id"], ""),
                checks=[evidence(p, name)[0] for name in p["models"]],
                layout=pattern_label(p),
                **({"sections": outlines(p["liners"])} if "liners" in p else {}),
                **({"pads": palm_outlines(p["cage"])} if "cage" in p else {}),
            )
        )
    parts = {
        p["id"]: encode(readstep(ROOT / "cad" / (p["file"] + ".step")))
        for p in PROFILES
    }
    parts.update({k: encode(v) for k, v in hardware().items()})
    bundle = dict(profiles=profiles, ears=EARS, parts=parts)
    portable(bundle)
    write_index(profiles)


def portable(bundle):
    """Pack the exact distributable files so local browsers can name downloads by model."""
    web = ROOT / "web"

    def read(name):
        return (web / name).read_text(encoding="utf8")

    def pack(path):
        return base64.b64encode(
            gzip.compress(path.read_bytes(), compresslevel=6, mtime=0)
        ).decode("ascii")

    files = {
        str(path.relative_to(ROOT).as_posix()): pack(path)
        for directory, pattern in [("cad", "*.step"), ("print", "*.stl")]
        for path in sorted((ROOT / directory).glob(pattern))
    }
    template = read("template.html").replace(
        'href="README.md"',
        'href="https://github.com/rovanji-pku/HandPack/tree/main/manual#assemble-the-joint" target="_blank" rel="noopener"',
    )
    template = template.replace("/* S68_STYLE */", read("style.css"))
    scripts = "<!--\n" + read("THREE-LICENSE.txt") + "\n-->\n"
    for name in ["three.min.js", "OrbitControls.js", "models.js", "gauge.js", "app.js"]:
        scripts += "\n<script>\n" + read(name) + "\n</script>\n"
    template = template.replace("<!-- S68_JS -->", scripts)

    def as_json(data):
        return json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")

    template = template.replace("S68_GEOMETRY", as_json(bundle)).replace(
        "S68_FILES", as_json(files)
    )
    (ROOT / "index.html").write_text(template, encoding="utf8", newline="\n")


def pattern_label(p):
    d, n, a = p["pattern"]
    if p["mode"] == "gauge":
        return "Ø49.4 housing"
    if "drive" in p:
        return f"Ø{d} · {n} radial"
    return {
        "A08": "4 on Ø50 + 2 on Ø63",
        "T02": "30 × 10 rectangle",
        "T26": "18.032 × 18.032",
        "T27": "Ø23.5 asymmetric",
        "T28": "Ø23.5 asymmetric",
        "T15": "Ø41 irregular",
        "T19": "20 × 38 rectangle",
    }.get(p["id"], f"Ø{d} " + ("radial" if p["mode"] == "radial" else f"PCD · {a}°"))


def model_link(name, side, p):
    param = "arm" if side == "arm" else "hand"
    slug = re.sub("[^a-z0-9]+", "-", name.split(" · ")[0].lower()).strip("-")
    slug = p.get("url_slug", slug)
    route = {"Factory adapter": "keep", "Bare wrist": "direct"}.get(
        p.get("mount"), "native"
    )
    return f"https://rovanji-pku.github.io/HandPack/?system=s68&{param}={slug}&{param}Mount={route}"


def write_index(profiles):
    index = [
        "# Find your model",
        "",
        "[Arms](#arms) · [Hands and grippers](#hands-and-grippers) · [Fit notes](#fit-notes) · [Model list CSV](models.csv) · [Assembly guide](README.md)",
        "",
        "Select a name to open the viewer or choose **3D** to inspect the plate. Pick one arm and one tool. Rows that share a plate number link to the same files. Check the exact device revision and any retained factory adapter in the fit notes before printing. Dimensions are in mm.",
        "",
    ]
    entries = []
    for side, heading in [("arm", "Arms"), ("tool", "Hands and grippers")]:
        index.extend(
            [
                "## " + heading,
                "",
                "Manufacturer and model | Print | CAD | Plate and fit notes | Native pattern | Check",
                "---|---|---|---|---|---",
            ]
        )
        models = sorted(
            ((name, p) for p in profiles if p["side"] == side for name in p["models"]),
            key=lambda pair: pair[0].casefold(),
        )
        for name, p in models:
            k = p["id"]
            stl = "print/" + p["file"] + ".stl"
            step = "cad/" + p["file"] + ".step"
            native = ("Gauge · " if k in LIMITS else "") + pattern_label(p)
            scope, report = evidence(p, name)
            url = model_link(name, side, p)
            index.append(
                f"**[{name}]({url}&view=device)** · [3D]({url}&view=plate) | [STL]({stl}) | [STEP]({step}) | [{k}](#{k.lower()}) | {native} | [{scope}]({report})"
            )
            entries.append(
                [
                    name,
                    side,
                    k,
                    stl,
                    step,
                    native,
                    p["basis"],
                    scope,
                    report,
                    LIMITS.get(k, ""),
                ]
            )
        index.append("")
    assert len({r[0] for r in entries}) == len(entries)
    with (ROOT / "models.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "model",
                "side",
                "plate",
                "print_path",
                "cad_path",
                "device_pattern",
                "basis",
                "check",
                "report",
                "restriction",
            ]
        )
        w.writerows(entries)
    index.extend(
        [
            "## Fit notes",
            "",
            "[Arms](#arms) · [Hands and grippers](#hands-and-grippers) · [Source data](catalog.json)",
            "",
        ]
    )
    for p in profiles:
        links = " ".join(f"[{i+1}]({url})" for i, url in enumerate(p["sources"]))
        index.extend(
            [
                f"### {p['id']}",
                "",
                f"**{' · '.join(p['models'])}**",
                "",
                f"{p['fix']} · Ø{p['bore']} bore · Print {p['bed']} face down.",
                "",
                p["note"],
                "",
                f"[STL](print/{p['file']}.stl) · [STEP](cad/{p['file']}.step) · Sources {links} · [Back to models](#find-your-model)",
                "",
            ]
        )
    (ROOT / "INDEX.md").write_text("\n".join(index), encoding="utf8")


if __name__ == "__main__":
    main()
