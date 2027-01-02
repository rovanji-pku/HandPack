"""Native sleeve trials with registered OEM meshes, using the distributed CAD.

The tests check the physical seating datum, guide material on both sides of
the wall, radial screw paths and direct bit access. Diameter probes use the
measured minor path through a mating part. No thread profile is inferred.
"""

from pathlib import Path
import csv, json, sys, math
import numpy as np
import trimesh as tm
from library import ROOT, RES, plane_z, family, xy
from mesh_check import registered, mesh, overlap, move, gauge
from piper_check import tri
from access import converter_trial
from manual.verify import load as classic
from direct.verify import load as rounded
from manual.parts import height
from direct.parts import BY_ID, ANGLES, place, xcyl, GRIP, HEAD_H

GAPS = [9, 7.5, 6, 5, 4, 3, 2, 1, 0.5, 0.2, 0.05, 0.005]
EPS = 1e-4
TOOL = {"T40A": "T29", "T40B": "T30", "T40G": "T31"}


def point(r, a, z):
    return [*xy(r, a), z]


def bit(r, a, z, diameter, end=59):
    return gauge([point(r, a, z), point(end, a, z), diameter])


def material(q, r, a, z):
    b = tm.creation.box(extents=[0.22, 0.22, 0.3])
    b.apply_translation(point(r, a, z))
    return overlap(q, b) / b.volume


def installation(c, native, system):
    k = c["plate"]
    f = family(k)
    is_arm = k == "A40G"
    wave = k in {"T40A", "T40B"}
    sign = 1 if is_arm else -1
    if system == "C05":
        path = ROOT / "library" / ("arms" if is_arm else "tools") / k
        code = k
        p = move(mesh(path / "plate.stl"), -plane_z(f))
    else:
        code = TOOL[k]
        meta = BY_ID[code]
        assert meta["clock"] == 0 and meta["mating"]["key"] == c["id"]
        if system == "E66":
            from axial.verify import device_frame

            model = device_frame(code)
        else:
            model = rounded(code) if system == "R66" else classic(code)
        p = move(tri(model), height(meta) + meta.get("sleeve", 0))
    hits = [overlap(p, move(native, sign * g)) for g in GAPS]
    bearing = overlap(p, move(native, -sign * 0.05))
    assert max(hits) < EPS and bearing > 0.02, (code, hits, bearing)
    original = [overlap(gauge(x), native) for x in c["probes"]]
    assert len(original) == len(f["angles"]) and max(original) < EPS
    # Probe the complete straight approach. A free hole in a removed
    # device would pass, so sample material under each actual screw head.
    axes = f["angles"]
    y = -3.5 if wave else 3.5
    if is_arm:
        # The head lives in the stock converter. Verify the clear driver
        # through the four gaps in the new arcs and the tap core separately.
        taps = []
        heads = [bit(28.44, a, y, 6.0) for a in axes] + [
            tri(converter_trial(a)) for a in axes
        ]
        face = [overlap(tri(converter_trial(a, -0.18)), native) for a in axes]
    else:
        r = f["spot"][1]
        head_d = 7 if wave else 5.5
        taps = [bit(r - (12 if wave else 14), a, y, f["m"], r) for a in axes]
        heads = [bit(r, a, y, head_d) for a in axes]
        face = [overlap(bit(r - 0.05, a, y, head_d, r), p) for a in axes]
    blocked = max(
        [overlap(u, p) for u in taps + heads] + [overlap(u, native) for u in heads]
    )
    if system == "R66":
        # Side joint screws are handled with the device already on its plate.
        for angle in ANGLES:
            check = tri(place(xcyl(1.7, GRIP + HEAD_H, 72), angle))
            blocked = max(
                blocked,
                overlap(move(check, height(meta) + meta.get("sleeve", 0)), native),
            )
    assert blocked < EPS and min(face) > 0.002, (system, code, blocked, face)
    if is_arm:
        inner, core, outer, z = 18.8, 22, 29.45, 1.4
        locations = [0, 20, 70, 96, 160, 205, 275, 340]
    elif wave:
        inner, core, outer, z = 12.12, 15.5, 21.5, -0.85
        locations = [0, 30, 52, 70, 111, 249, 290, 310, 339]
    else:
        inner, core, outer, z = 11.15, 15.5, 21.7, 2.5
        locations = [0, 30, 60, 85, 145, 170, 210, 248, 291, 345]
    fractions = [
        material(q, r, a, z)
        for a in locations
        for q, r in [(p, inner), (native, core), (p, outer)]
    ]
    if wave:
        # At screw height, only sample the webs between the through bores.
        # The shallower plane also covers the face just above each bore.
        for a in [29, 45, 307, 327]:
            for q, r in [(p, inner), (native, core), (p, outer)]:
                fractions.append(material(q, r, a, -3.50))
    assert min(fractions) > 0.97, (system, code, locations, np.round(fractions, 3))
    cable = 0
    if wave:
        # Reserved aperture behind the open side, separate from a physical plug.
        window = tm.creation.box(extents=[24, 16.8, 4.6]).apply_translation(
            [-18, 0, -3.0]
        )
        cable = overlap(window, p)
        assert cable < EPS, (code, cable)
    return dict(
        plate=code,
        system=system,
        model=c["id"],
        positions=len(hits),
        max_mm3=round(max(hits), 6),
        stop_mm3=round(bearing, 5),
        side_axes=len(axes),
        driver_mm3=round(blocked, 6),
        screw_witness_mm3=round(min(face), 6),
        supports=len(fractions) // 3,
        material_fraction_min=round(min(fractions), 5),
        plate_exit_mm3=round(cable, 6) if wave else "",
        status="clear",
    )


def main():
    source = Path(sys.argv[1])
    rules = json.loads((ROOT / "catalog/mesh_registrations.json").read_text())
    rows = []
    for c in rules:
        if c["plate"] not in [*TOOL, "A40G"]:
            continue
        ref = registered(source, c)
        for system in ["C05"] if c["plate"] == "A40G" else ["C05", "R66", "S68"]:
            r = installation(c, ref, system)
            rows.append(r)
            print(system, r["plate"], "passed", flush=True)
    assert len(rows) == 10
    with (RES / "socket_checks.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        len(rows),
        "installed sockets,",
        sum(r["positions"] for r in rows),
        "insertion positions",
    )


if __name__ == "__main__":
    main()
