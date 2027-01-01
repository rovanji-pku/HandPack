"""Prepare local browser data from the released STEP files."""

import base64
import json
import numpy as np
from handpack.kernel import mesh, readstep
from .parts import ROOT, PROFILES, EARS, hardware, positions, height, NUT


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
    if p["mode"] == "radial":
        return "4 × M3 × 8 radial · 2.4 mm nominal entry"
    if p["mode"] == "nut":
        af, h = NUT[m]
        return f"{n} × M{m} through OEM + nuts · {af} AF × {h:g} mm"
    grip = height(p) - m - 0.5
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
            )
        )
    parts = {
        p["id"]: encode(readstep(ROOT / "cad" / (p["id"] + ".step"))) for p in PROFILES
    }
    parts.update({k: encode(v) for k, v in hardware().items()})
    bundle = dict(profiles=profiles, ears=EARS, parts=parts)
    (ROOT / "web" / "models.js").write_text(
        "const S68=" + json.dumps(bundle, separators=(",", ":")) + ";\n",
        encoding="utf8",
    )
    index = [
        "# Device index",
        "",
        "Select one arm and one tool. Each file contains one part. All dimensions are in mm. [Assembly guide](README.md) · [Source data](catalog.json)",
        "",
    ]
    for side in ("arm", "tool"):
        index.extend(
            [
                "## " + side.capitalize() + " plates",
                "",
                "Plate | Device or retained coupler | Native pattern | Hardware at device | Basis & sources",
                "---|---|---|---|---",
            ]
        )
        for p in profiles:
            if p["side"] != side:
                continue
            k = p["id"]
            links = " ".join(f"[{i+1}]({url})" for i, url in enumerate(p["sources"]))
            d, n, a = p["pattern"]
            label = {
                "T02": "30 × 10 rectangle",
                "T15": "Ø41 irregular",
                "T19": "20 × 38 rectangle",
            }.get(k, f"Ø{d} " + ("radial" if p["mode"] == "radial" else f"PCD · {a}°"))
            index.append(
                f"**{k}** [STL](print/{k}.stl) [STEP](cad/{k}.step) | {', '.join(p['models'])} | {label} | {p['fix']} | {p['basis']} {links}"
            )
        index.append("")
    index.extend(
        [
            "## Before fitting",
            "",
            "Plate | Print bed face | Through bore | Checks",
            "---|---|---|---",
        ]
    )
    for p in profiles:
        index.append(f"{p['id']} | {p['bed']} | Ø{p['bore']} | {p['note']}")
    (ROOT / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
