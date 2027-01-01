"""Make a dimensioned cross-section from the public plate files.

All solid contours are HandPack CAD. The stock lines indicate measured mating
boundaries only. They intentionally omit internal geometry of the equipment.
"""

import math
from pathlib import Path
from html import escape
import numpy as np
import trimesh as tm
from library import ROOT
from retained_check import native_plate
from handpack.kernel import mesh

INK = "#173d51"
CUP = "#325e78"
LAND = "#008a80"
OEM = "#ca761c"
GREY = "#516e7b"
PAPER = "#f8faf9"
W, H = 1460, 822


def section(plate, depth):
    vs, f = mesh(plate)
    m = tm.Trimesh(np.array(vs).reshape(-1, 3), np.array(f).reshape(-1, 3))
    path = m.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, -depth])
    loops = path.discrete
    assert all(np.linalg.norm(r[0] - r[-1]) < 1e-6 for r in loops)
    return [a[:, :2] for a in loops]


def make():
    tags = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<title>Inside the retained five-millimetre wrist ring</title>",
        '<rect width="1460" height="822" rx="28" fill="#ecf2f3"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]
    add = tags.append

    def rect(x, y, w, h, r, color):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')

    def txt(x, y, msg, size=20, col=INK, b=400, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}" font-weight="{b}" text-anchor="{anchor}">{escape(msg)}</text>'
        )

    def line(x, y, u, v, c, w=2, dash=""):
        add(
            f'<path d="M{x:.2f} {y:.2f}L{u:.2f} {v:.2f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-dasharray="{dash or "none"}"/>'
        )

    txt(50, 57, "Inside the retained wrist ring", 37, INK, 700)
    for x, col, tag in [
        (775, CUP, "Outer cup"),
        (975, LAND, "Inner supports"),
        (1215, OEM, "Original wall"),
    ]:
        rect(x, 38, 24, 15, 4, col)
        txt(x + 35, 53, tag, 20, col, 600)
    for pos, system, k, name, printed in [
        (0, "C05", "T24", "H2 A1  /  W0611", False),
        (1, "R66", "T20", "H6 S611", True),
    ]:
        x = 34 + pos * 707
        rect(x, 90, 684, 644, 19, "#ffffff")
        label, s, p, angles = native_plate(system, k)
        txt(x + 30, 134, system + "    /    " + label, 20, LAND, 700)
        txt(x + 654, 134, name, 23, INK, 700, "end")
        cx, cy, sc = x + 342, 380, 10.6

        def px(a):
            return cx + a * sc

        def py(a):
            return cy - a * sc

        loops = section(s, 0.60)
        paths = {CUP: [], LAND: []}
        for loop in loops:
            points = ["%.2f %.2f" % (px(u), py(v)) for u, v in loop]
            shade = LAND if np.max(np.linalg.norm(loop, axis=1)) < 11 else CUP
            paths[shade].append("M" + "L".join(points) + "Z")
        assert len(paths[LAND]) == 3 and len(paths[CUP]) >= 2
        for c, items in paths.items():
            add(f'<path d="{"".join(items)}" fill="{c}" fill-rule="evenodd"/>')
        r, flat, axis = (12.5, 7, "+Y") if printed else (15, 9, "+X")
        add(
            f'<circle cx="{cx}" cy="{cy}" r="{r*sc}" stroke="{OEM}" stroke-width="1.8" stroke-dasharray="8 4" fill="none"/>'
        )
        for sign in [-1, 1]:
            t = sign * flat
            if printed:
                line(px(t), py(-2.85), px(t), py(2.85), OEM, 1.8)
            else:
                line(px(-3.45), py(t), px(3.45), py(t), OEM, 1.8)
        txt(cx, cy + 5, "Lead", 16, GREY, 600, "middle")
        txt(x + 35, 183, "+Y", 17, GREY, 700)
        line(x + 47, 194, x + 47, 224, GREY, 2)
        line(x + 47, 224, x + 79, 224, GREY, 2)
        txt(x + 86, 230, "+X", 17, GREY, 700)
        txt(x + 654, 186, "Ø" + str(2 * r), 19, OEM, 700, "end")
        txt(x + 654, 209, "stock OD", 16, GREY, 400, "end")
        txt(
            cx,
            622,
            "Round end " + axis + "     /     " + str(p["reach"]) + " mm rail depth",
            23,
            INK,
            700,
            "middle",
        )
        line(x + 28, 646, x + 656, 646, "#d1dcdf", 1)
        for x0, tag, value in [
            (26, "INNER GAP", flat - p["outside"]),
            (249, "OUTER GAP", 0.35 if printed else 0.175),
            (474, "CUP ID", 2 * r + (0.7 if printed else 0.35)),
        ]:
            txt(x + x0, 674, tag, 15, GREY, 700)
            txt(x + x0, 708, f"{value:g} mm", 23, INK, 700)
    txt(
        48,
        772,
        "View from +Z at 0.60 mm inside the ring. The orange marks locate the original outer diameter and the two inner flats.",
        20,
        INK,
        500,
    )
    txt(
        48,
        802,
        "Gaps are nominal and shown at one side. The six radial screws provide retention. The original axial screws stay installed.",
        20,
        GREY,
    )
    target = ROOT / "retained.svg"
    target.write_text(
        "\n".join(tags + ["</g></svg>", ""]), encoding="utf8", newline="\n"
    )
    print(target.name)


if __name__ == "__main__":
    make()
