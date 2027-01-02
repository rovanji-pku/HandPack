"""Slice published E66 solids in assembly coordinates. No OEM geometry is embedded."""

import csv
import numpy as np
from shapely import contains_xy
from xml.sax.saxutils import escape
from shapely.geometry import Point
from .verify import load
from .parts import ROOT, BY_ID, ANGLES, R, EAR, xy, offset, common, box, outline
from direct.loads import datum, polygonize


# The signed depth of each plane is relative to the common joint face.
ROWS = [
    ("T01", "PiPER · converter", -11.60),
    ("T31", "PiPER · bare nose", -14.00),
    ("T09", "OmniHand O12 · flange", -13.90),
    ("T12", "Ruiyan H2 · ring", -12.00),
    ("T24", "Ruiyan H2 · bare", -11.90),
    ("T21", "Ruiyan · Ø34 socket", -10.80),
    ("T13", "Ruiyan H6 · ring", -12.00),
    ("T25", "Ruiyan H6 · bare", -11.90),
    ("T22", "Ruiyan · three lobes", -10.80),
    ("T11", "Ruiyan · Ø34 ring", -10.80),
    ("T20", "Ruiyan · Ø36 ring", -10.80),
    ("T14", "Ruiyan H7 · TT", -10.80),
    ("T29", "Wave W01 · wrist A", -10.85),
    ("T30", "Wave W01 · wrist B", -10.85),
    ("T23", "OmniHand Pro · D seat", -10.85),
]


def cut_plane(key):
    k, z = key
    return common(offset(load(k), z=-z), box(-60, -60, 0, 120, 120, 60))


def path(coords):
    # The viewer is at -Z. +X is to the left, +Y is up.
    return "M" + " ".join(f"{-x:.3f},{-y:.3f}" for x, y in coords) + "Z"


def shape(s):
    if s.geom_type == "MultiPolygon":
        return "".join(shape(part) for part in s.geoms)
    assert s.geom_type == "Polygon"
    return path(s.exterior.coords) + "".join(path(q.coords) for q in s.interiors)


def plate(k, z):
    native = datum((k, z), 0.003, cut_plane)
    r = BY_ID[k]["diameter"] / 2
    base = (
        shape(Point(0, 0).buffer(r, quad_segs=80))
        if r > R + EAR
        else path(polygonize(outline(r, 0, 0), 0.007))
    )
    assert max(abs(t) for t in native.bounds) < r + 0.01
    print(k, z, round(native.area, 3), flush=True)
    out = [
        f'<path fill="#e7eef0" stroke="#a3b9c2" stroke-width=".26" d="{base}"/>',
        f'<path fill="#067c71" stroke="#075d5c" stroke-width=".11" fill-rule="evenodd" d="{shape(native)}"/>',
    ]
    for i, a in enumerate(ANGLES):
        x, y = xy(R, a)
        out.append(
            f'<circle cx="{-x:.3f}" cy="{-y:.3f}" r="2.75" fill="#e5a04c" stroke="#965317" stroke-width=".2"/>'
        )
        if not i:
            out.append(f'<circle cx="{-x:.3f}" cy="{-y:.3f}" r=".98" fill="#663a23"/>')
    return "".join(out)


def guard_windows():
    # Probe the remaining lips between loading windows. Sampling at the
    # centre of each interval avoids classifying points on an exact edge.
    rows = []
    for k, z, outer, inner in [
        ("A01", 11.7, 30, 7.9),
        ("A09", 11.7, 32.5, 7.9),
        ("T01", -11.6, 29.8, 26),
        ("T07", -10.8, 31.5, None),
    ]:
        part = datum((k, z), 0.003, cut_plane)

        def at(r, angles):
            t = np.radians(angles)
            return contains_xy(part, r * np.cos(t), r * np.sin(t))

        samples = np.arange(7200) * 0.05 + 0.025
        present = at(outer, samples)
        assert not at(outer, ANGLES).any()
        arcs = np.count_nonzero(present & ~np.roll(present, 1))
        assert arcs == 4
        inner_span = ""
        if inner is not None:
            angles = samples
            if k == "T01":
                # Limit this check to the rib. The separate stop at 120°
                # touches this radius but does not extend the 226° rib.
                angles = samples[(samples > 127) & (samples < 353)]
            assert at(inner, angles).all()
            inner_span = round(len(angles) * 0.05, 2)
        row = dict(
            plate=k,
            section_z_mm=z,
            outer_radius_mm=outer,
            outer_sampled_deg=round(float(present.sum()) * 0.05, 2),
            outer_segments=int(arcs),
            inner_radius_mm=inner or "",
            inner_verified_deg=inner_span,
            step_deg=0.05,
        )
        rows.append(row)
    with (ROOT / "guards.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    guard_windows()
    w = 1320
    h = 2325
    out = [
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="t">',
        '<title id="t">Fifteen E66 wrist sections projected onto the same axial screw pattern</title>',
        '<rect width="100%" height="100%" rx="21" fill="#f5f8f9"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#143849">',
    ]

    def text(x, y, txt, size=20, weight=500, attr=""):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" {attr}>{escape(txt)}</text>'
        )

    text(
        45,
        52,
        "HANDPACK    /    E66    /    TOOL SIDE",
        21,
        700,
        'fill="#05776b" letter-spacing="2"',
    )
    text(45, 113, "One screw pattern, fifteen wrist sections", 46, 650)
    text(
        45,
        155,
        "View from −Z. All plates share a scale. The section depth is measured from the joint plane.",
        24,
    )
    for x, color, label in (
        (50, "#067c71", "Material at the marked Z"),
        (480, "#e5a04c", "M3 heads in projection"),
        (880, "#e7eef0", "Plate outline"),
    ):
        out.append(
            f'<circle cx="{x+9}" cy="203" r="10" fill="{color}" stroke="#789099" stroke-width=".7"/>'
        )
        text(x + 32, 211, label, 22)
    for i, (k, title, z) in enumerate(ROWS):
        x = 30 + (i % 3) * 424
        y = 244 + (i // 3) * 400
        out.append(
            f'<rect x="{x}" y="{y}" width="411" height="386" rx="15" fill="#ffffff" stroke="#d9e4e7"/>'
        )
        text(x + 17, y + 39, k, 23, 700, 'fill="#04786c"')
        text(x + 85, y + 39, title, 23, 600)
        out.append(
            f'<g transform="translate({x+205.5} {y+197}) scale(3.52)">'
            + plate(k, z)
            + "</g>"
        )
        text(
            x + 20,
            y + 365,
            f"Z {z:.2f} mm".replace("-", "−"),
            20,
            500,
            'fill="#516975"',
        )
        clock = BY_ID[k]["clock"]
        text(
            x + 391,
            y + 365,
            f"Clock {clock:+g}°".replace("-", "−").replace("+0°", "0°"),
            20,
            500,
            'fill="#516975" text-anchor="end"',
        )
    text(
        46,
        h - 46,
        "The dot marks the long pilot. Z sections show HandPack material only. Confirm the selected wrist revision.",
        21,
        500,
    )
    out.append("</g></svg>")
    (ROOT / "sections.svg").write_text(
        "\n".join(out) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    main()
