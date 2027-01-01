"""Device datum sheets in mm. DXF layers describe features, never a tool path."""

import math, json, html, textwrap, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
REG = {
    a["key"]: a
    for a in json.loads((ROOT / "catalog/families.json").read_text(encoding="utf8"))
}


def fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if isinstance(v, (float, int)) else str(v)


def xy(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def axes(s):
    if s["layout"] in ("radial", "lateral", "housing"):
        return []
    return s.get("points") or [
        xy(s["pcd"] / 2, s.get("phase", 0) + 360 * i / s["n"]) for i in range(s["n"])
    ]


def summary(s):
    k = s["key"]
    if s["style"] == "housing":
        return "Housing fit only / no fasteners"
    if s["layout"] == "lateral":
        return "4 side threads / 22 mm spacing"
    if s["layout"] == "radial":
        return f"{s['n']} radial axes / Ø{fmt(s['bore'])} bores"
    if k == "T23W":
        return "3 of 4 / handed / Ø23.5 circle"
    if k == "T41R":
        return "4 asymmetric / Ø41 circle"
    if s.get("points"):
        x, y = s["points"][0]
        return f"{s['n']} positions / {fmt(abs(2*x))} × {fmt(abs(2*y))}"
    return f"{s['n']} positions / Ø{fmt(s['pcd'])} circle"


def spec(s):
    k = s["key"]
    a = []
    if s["style"] == "housing":
        a.append(
            "No retention. Clear the Ø49.4 housing. The Ø41 holes lie inside the assembly."
        )
    elif s["layout"] == "lateral":
        a += [
            "M4 tap cores Ø3.3 on ±X. Y = ±11. Axes 4 from the hand seat.",
            "Tongue span 18.92. Check toe fillets and tool access.",
        ]
    elif s["layout"] == "radial":
        a += [
            f"Side bores Ø{fmt(s['bore'])}, {fmt(s['station'])} from the device seat.",
            "Azimuths (°) " + ", ".join(fmt(v) for v in s["angles"]) + ".",
        ]
        if "spot" in s:
            a.append(
                "Spot faces Ø" + fmt(s["spot"][0]) + " at R" + fmt(s["spot"][1]) + "."
            )
        if s["style"] == "spigot" or k == "A40G":
            a.append(
                f"Insert Ø{fmt(s['outer'])} × {fmt(s['skirt'])}. Confirm usable thread depth."
            )
        if "flat" in s:
            a.append(
                "Flat at "
                + ("-X" if k in ("A40G", "T40G") else "+Y")
                + " "
                + fmt(s["flat"])
                + " from centre."
            )
        if s["style"] == "socket":
            a.append(
                f"Sleeve ID Ø{fmt(s['port'])}, OD Ø{fmt(s['outer'])}. Lip projects {fmt(s['skirt'])}."
            )
        if "wrap" in s:
            i, o, h, span = s["wrap"]
            a.append(
                f"Four {span}° arcs, ID Ø{i} × {h} reach. Check the 90° stock countersinks."
            )
        if "post" in s:
            p = s["post"]
            a.append(f"Inner guide Ø{p['od']} × {p['depth']}. Lead at −X.")
            if p["split"]:
                a.append("Keep the two 5.4 gaps at ±Y free.")
        if "nose" in s:
            d, h = s["nose"]
            a.append(f"Inside support Ø{d} × {h} from pocket floor.")
        if "core" in s:
            d, b, h, _ = s["core"]
            a.append(f"Inside support Ø{d} × {h}, central opening Ø{b}.")
        if "shield" in s:
            b, d, h = s["shield"]
            a.append(f"Outer cuff ID Ø{b}, OD Ø{d}, reach {h}.")
        if "throat" in s:
            a.append(
                "Socket Ø"
                + fmt(s["throat"])
                + ". Check the cable side before tightening."
            )
        if "liners" in s:
            p = s["liners"]
            w, h = p["opening"]
            axis = "+X" if p["angle"] == 0 else "+Y"
            a.append(f"Round end at {axis}. Twin inner rails {p['reach']} deep.")
            a.append(f"Lead window {w} × {h} plus central bore.")
        if s["style"] == "ring":
            a.append(
                "Leave the six original axial screws in the ring. Use the radial axes."
            )
        if k == "T38O":
            a.append(
                "Leave the +X sector open for the lead. Match adapter 230100169901."
            )
        if k == "T30R":
            a.append("The cable slot replaces the sixth hole at 270°.")
    else:
        t = "Tap core" if s["layout"] == "tap" else "Clearance"
        a.append(
            f"{t} Ø{fmt(s['bore'])}"
            + (
                f" for intended M{fmt(s['m'])}."
                if s["style"] != "gauge"
                else ". Gauge only."
            )
        )
        if "head" in s:
            a.append(
                "Head pocket Ø"
                + fmt(s["head"])
                + " × "
                + fmt(s["sink"])
                + " deep. Confirm head type."
            )
        if not s.get("points"):
            a.append(f"Start {fmt(s['phase'])}° from +X, pitch {fmt(360/s['n'])}°.")
        if k == "T23W":
            a += [
                "Use 1 + 2 with 3 for right or 4 for left.",
                "Do not fill the spare position or the small auxiliary holes.",
            ]
        if k == "T50O":
            a.append("Only for flange 230100169901. No S63.")
            a.append(f"Pilot Ø{s['land_diameter']}, projects {s['skirt']}.")
            a.append("Eight 30° rim guards at Ø69.4 ID, 5.8 high.")
            a.append("Seat the eight rear screws before the flange.")
        if k == "T27":
            a.append(
                "M3 limit feature at R24.875 / 120°. Inspect the orientation slot."
            )
            g = s["tracks"]
            a.append(
                f"Two inner ribs R{g['radii'][0]}–{g['radii'][1]}, reach {g['depth']}."
            )
        if k == "T30x10":
            a.append(
                "Two selected diagonal locators. Keep the centre and side channels clear."
            )
        if k == "T50":
            a.append(
                "Fit the optional index only where the device has a matching bore."
            )
        if k == "T49":
            a.append("Use only the subset of M4 holes exposed by the retained ring.")
        if k == "A80":
            a.append("Crown includes the offset neck. Check the wrist moment.")
    if "cage" in s:
        cage = s["cage"]
        a.append(
            f"{len(cage['inner_angles'])} inner guides, reach {cage['inner_depth']}. Six tapered guards, reach {cage['outer_depth']}."
        )
        a.append("Guide outlines 0.5 into the wrist.")
        if k == "T20D":
            a.append("Terminal relief Ø16.4 × 3.65.")
    if "male" in s:
        a.append(
            "Register Ø" + fmt(s["male"][0]) + " × " + fmt(s["male"][1]) + " high."
        )
    for n, v in [
        ("relief_center", "Counterbore"),
        ("pilot", "Centring land"),
        ("relief", "Boss relief"),
    ]:
        if n in s:
            a.append(v + " Ø" + fmt(s[n][0]) + " × " + fmt(s[n][1]) + ".")
    if s.get("lip"):
        a.append("Guide ID Ø" + fmt(s["lip"][0]) + ", height " + fmt(s["lip"][2]) + ".")
    if s.get("pins"):
        a.append(
            "Index / guide Ø"
            + fmt(s["pins"][0][2])
            + " × "
            + fmt(s["pins"][0][3])
            + " deep."
        )
    if "slot" in s:
        a.append("Cable opening " + fmt(s["slot"][0]) + " × " + fmt(s["slot"][1]) + ".")
    if s.get("port") and s["style"] != "socket":
        a.append("Central opening Ø" + fmt(s["port"]) + ".")
    return a


COL = dict(
    BORE="#007873",
    CORE="#007873",
    GUIDE="#c26029",
    SIDE="#914d16",
    HEAD="#798c9b",
    PITCH="#adbac2",
    RELIEF="#6c8799",
    OPENING="#8b679b",
    AUX="#9a6d3c",
    CENTER="#b1bec6",
    EXTENT="#344e62",
)


def entities(s):
    k = s["key"]
    rad = s["layout"] == "radial"
    features = []

    def C(l, x, y, d):
        features.append((l, "CIRCLE", x, y, d / 2))

    def L(l, x, y, u, v):
        features.append((l, "LINE", x, y, u, v))

    def poly(l, pts):
        for a, b in zip(pts, pts[1:] + pts[:1]):
            L(l, *a, *b)

    L("CENTER", -56, 0, 56, 0)
    L("CENTER", 0, -56, 0, 56)
    C("EXTENT", 0, 0, s["od"])
    if s["pcd"] > 0:
        C("PITCH", 0, 0, s["pcd"])
    if s.get("port"):
        C("OPENING", 0, 0, s["port"])
    if s.get("lip"):
        for d in s["lip"][:2]:
            C("RELIEF", 0, 0, d)
    if "cage" in s:
        from handpack.ring_support import palm_outlines

        for contour in palm_outlines(s["cage"]):
            poly("GUIDE", contour)
        if k == "T20D":
            C("RELIEF", 0, 0, s["window"][0])
    if "liners" in s:
        from handpack.ring_support import outlines

        tabs = outlines(s["liners"])
        for pad in tabs["pads"]:
            poly("GUIDE", pad)
        poly("OPENING", tabs["window"])
    if "flanks" in s:
        C("GUIDE", 0, 0, s["land_diameter"])
        ri, ro, h, span = s["flanks"]
        for a in range(0, 360, 45):
            ticks = [a + span * (i / 20 - 0.5) for i in range(21)]
            poly(
                "GUIDE",
                [xy(ri / 2, t) for t in ticks]
                + [xy(ro / 2, t) for t in reversed(ticks)],
            )
    if "wrap" in s:
        ri, ro, h, span = s["wrap"]
        for a in range(0, 360, 90):
            ticks = [a + span * (i / 32 - 0.5) for i in range(33)]
            poly(
                "GUIDE",
                [xy(ri / 2, t) for t in ticks]
                + [xy(ro / 2, t) for t in reversed(ticks)],
            )
    if "post" in s:
        for a, span in s["post"]["arcs"]:
            n = math.ceil(span / 2)
            ticks = [a + span * i / n for i in range(n + 1)]
            poly(
                "GUIDE",
                [xy(s["post"]["od"] / 2, t) for t in ticks]
                + [xy(s["port"] / 2 + 0.12, t) for t in reversed(ticks)],
            )
        if s["post"]["split"]:
            for x in [-s["post"]["split"] / 2, s["post"]["split"] / 2]:
                for v in [-1, 1]:
                    L("GUIDE", x, v * 20.2, x, v * 28)
    if "nose" in s:
        C("GUIDE", 0, 0, s["nose"][0])
    if "tracks" in s:
        guide = s["tracks"]
        for start, span in guide["spans"]:
            r1, r2 = guide["radii"]
            ticks = [
                start + span * i / math.ceil(span / 2)
                for i in range(math.ceil(span / 2) + 1)
            ]
            poly(
                "GUIDE",
                [xy(r1, t) for t in ticks] + [xy(r2, t) for t in reversed(ticks)],
            )
    for tag in ("male", "pilot", "relief_center"):
        if tag in s:
            C("GUIDE", 0, 0, s[tag][0])
    for x, y in axes(s):
        C("CORE" if s["layout"] == "tap" else "BORE", x, y, s["bore"])
        L("CENTER", x - 0.9, y, x + 0.9, y)
        L("CENTER", x, y - 0.9, x, y + 0.9)
        if s.get("head"):
            C("HEAD", x, y, s["head"])
        if s.get("relief"):
            C("RELIEF", x, y, s["relief"][0])
    for r, t, d, _ in s.get("pins", []):
        C("GUIDE", *xy(r, t), d)
    for r, t, d, _ in s.get("aux", []):
        C("AUX", *xy(r, t), d)
    for x, y, d in s.get("aux_xy", []):
        C("AUX", x, y, d)
    if s.get("slot"):
        w, h, x, y = s["slot"]
        w /= 2
        h /= 2
        c = 0.85
        poly(
            "OPENING",
            [
                (x + a, y + b)
                for a, b in [
                    (-w + c, -h),
                    (w - c, -h),
                    (w, -h + c),
                    (w, h - c),
                    (w - c, h),
                    (-w + c, h),
                    (-w, h - c),
                    (-w, -h + c),
                ]
            ],
        )
    if rad:
        C("RELIEF", 0, 0, s["outer"])
        for name in ("shield", "core"):
            if name in s:
                for d in s[name][:2]:
                    C("GUIDE", 0, 0, d)
        if "throat" in s:
            C("RELIEF", 0, 0, s["throat"])
        for a in s["angles"]:
            L("SIDE", *xy(8, a), *xy(33, a))
        if "flat" in s:
            v = s["flat"]
            w = math.sqrt(((s.get("throat") or s["outer"]) / 2) ** 2 - v * v)
            if k == "T38P":
                L("GUIDE", -w, v, w, v)
            else:
                L("GUIDE", -v, -w, -v, w)
    if k == "T22W":
        for y in (11, -11):
            L("SIDE", -19, y, 19, y)
            poly(
                "RELIEF",
                [
                    (x, y + j)
                    for x, j in [
                        (-9.46, -3.75),
                        (9.46, -3.75),
                        (9.46, 3.75),
                        (-9.46, 3.75),
                    ]
                ],
            )
    if k == "T38O":
        poly("OPENING", s["throat_cut"])
    return features


def dxf(features):
    data = [
        "0",
        "SECTION",
        "2",
        "HEADER",
        "9",
        "$ACADVER",
        "1",
        "AC1015",
        "9",
        "$INSUNITS",
        "70",
        "4",
        "0",
        "ENDSEC",
        "0",
        "SECTION",
        "2",
        "ENTITIES",
    ]
    for l, kind, x, y, *v in features:
        data.extend(["0", kind, "8", l, "10", fmt(x), "20", fmt(y), "30", "0"])
        data.extend(
            ["40", fmt(v[0])]
            if kind == "CIRCLE"
            else ["11", fmt(v[0]), "21", fmt(v[1]), "31", "0"]
        )
    return "\n".join(data + ["0", "ENDSEC", "0", "EOF"]) + "\n"


def svg(s, features):
    k = s["key"]
    t = s["side"].upper()
    a = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
        f"<title>HandPack C05 {k} / device interface gauge</title>",
        '<rect width="210" height="297" fill="white"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def tx(x, y, b, size=3.2, col="#203947", bold=400, anchor="start"):
        a.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{col}" font-weight="{bold}">{html.escape(str(b))}</text>'
        )

    def ln(x, y, u, v, c="#c3d0d5", w=0.24):
        a.append(f'<path d="M{x} {y}L{u} {v}" stroke="{c}" stroke-width="{w}"/>')

    tx(13, 14, "HANDPACK    /    C05      +      DEVICE DATUM", 3, "#087870", 700)
    tx(197, 14, "1 : 1    /    A4    /    mm", 3.1, anchor="end")
    tx(13, 26, k + "     " + s["name"], 6, "#162e3c", 700)
    tx(197, 26, t, 3.2, anchor="end")
    ln(13, 31, 197, 31)
    a.append('<g transform="translate(105 95) scale(1 -1)" fill="none">')
    for l, kind, x, y, *q in features:
        attrs = f'stroke="{COL[l]}" stroke-width="{.38 if l in ("BORE","CORE","GUIDE","SIDE") else .205}"'
        if l in ("CENTER", "PITCH", "EXTENT", "HEAD", "SIDE"):
            attrs += ' stroke-dasharray="1.4 1"'
        if kind == "CIRCLE":
            a.append(f'<circle cx="{x}" cy="{y}" r="{q[0]}" {attrs}/>')
        else:
            a.append(f'<path d="M{x} {y}L{q[0]} {q[1]}" {attrs}/>')
    a.append("</g>")
    tx(105, 36, "+Y", 3, anchor="middle")
    tx(164, 96, "+X")
    tx(14, 40, "VIEW", 2.55, "#627a86", 700)
    tx(14, 45, "From +Z", 2.95)
    tx(14, 49.5, "toward −Z", 2.95)
    tx(14, 141, "Outlines show nominal extents.", 2.4)
    tx(14, 145, "Use STEP for the solid.", 2.4)
    if s.get("points"):
        for i, (x, y) in enumerate(axes(s), 1):
            tx(
                105 + x + (4.5 if x >= 0 else -4.5),
                95 - y + 0.9,
                i,
                2.8,
                "#007873",
                700,
                "middle",
            )
    tx(105, 156, summary(s), 4, "#087870", 700, "middle")
    ln(13, 161, 197, 161)
    tx(13, 169, "DEVICE FEATURES", 3.1, "#087870", 700)
    tx(117, 169, "COORDINATES", 3.1, "#087870", 700)
    y = 176
    for entry in spec(s):
        for line in textwrap.wrap(entry, 53):
            tx(13, y, line, 3)
            y += 4.25
        y += 0.75
    assert y < 248, (k, y)
    coords = axes(s)
    if coords:
        tx(117, 176, "No.     X (mm)               Y (mm)", 2.9, "#637e8a")
        for i, (x, y) in enumerate(coords, 1):
            for pos, val in [(117, i), (128, fmt(x)), (156, fmt(y))]:
                tx(pos, 176 + i * 4.6, val, 3.05)
    elif s["layout"] == "radial":
        tx(117, 176, "Radial axes from +X, counterclockwise", 2.9)
        for i, deg in enumerate(s["angles"], 1):
            tx(117, 176 + 4.6 * i, f"{i}      {deg}°", 3.05)
    elif k == "T22W":
        tx(117, 177, "±X direction at Y = ±11 mm", 3)
    else:
        tx(117, 177, "No fixing points", 3)
    for i, (color, tag) in enumerate(
        [
            ("BORE", "Axial"),
            ("GUIDE", "Register"),
            ("OPENING", "Opening"),
            ("SIDE", "Side axis"),
        ]
    ):
        x = 13 + 45 * i
        ln(x, 241, x + 7, 241, COL[color], 0.58)
        tx(x + 9, 242, tag, 3.1)
    ln(13, 247, 197, 247)
    tx(
        13,
        254,
        "Print at actual size. Check the 100 mm bar before using the sheet.",
        3.25,
        "#163744",
        700,
    )
    tx(
        13,
        260,
        "Device features only. Side axes are sight lines. Thread callouts are preliminary.",
        3.1,
    )
    tx(
        13,
        265,
        "Match the reference view before overlaying the sheet. Use the STEP for depth and assembly features.",
        3.1,
    )
    ln(55, 275, 155, 275, "#142e3b", 0.42)
    for i in range(11):
        ln(
            55 + 10 * i,
            275,
            55 + 10 * i,
            275 - (3 if i % 5 == 0 else 1.55),
            "#142e3b",
            0.28,
        )
    tx(105, 281, "100 mm", 3.2, anchor="middle")
    tx(13, 288, "HandPack     /     rovanji-pku", 2.7)
    tx(197, 288, k + "     /     FIT GAUGE", 2.7, anchor="end")
    return "".join(a + ["</g></svg>"])


def run():
    for k, s in REG.items():
        folder = ROOT / "library" / (s["side"] + "s") / k
        features = entities(s)
        (folder / "face.svg").write_text(
            svg(s, features) + "\n", encoding="utf8", newline="\n"
        )
        (folder / "face.dxf").write_text(dxf(features), encoding="ascii", newline="\n")
    print("Gauge sets", len(REG))


if __name__ == "__main__":
    run()
