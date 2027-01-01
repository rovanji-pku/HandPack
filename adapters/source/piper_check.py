"""Compare the PiPER inner and outer stops with the original visual solids.
The two converter registrations differ by 60 degrees about +Z.
"""

import argparse, json
import math
from pathlib import Path
import numpy as np
from mesh_check import ROOT, registered, overlap, move, mesh, tm
from library import CH, family, plane_z, module_parts, stage, readstep
from handpack.kernel import mesh as triangles

GAPS = (10, 7, 5, 3, 2, 1, 0.50, 0.20, 0.05, 0.005)
EPS = 1e-4


def tri(q):
    v, f = triangles(q)
    p = tm.Trimesh(np.asarray(v).reshape(-1, 3), np.asarray(f).reshape(-1, 3))
    assert p.is_volume
    return p


def witness(part, stock, inside, outside, theta, z):
    # Small blocks in both HandPack walls and the intervening OEM material.
    # The nominal OEM surface must be bracketed by real positive material.
    stock_r = 12.8 if inside < 14 else 28.1

    def sample(x):
        b = tm.creation.box([0.18, 0.55, 0.35])
        b.apply_translation([x, 0, z])
        return b.apply_transform(
            tm.transformations.rotation_matrix(math.radians(theta), [0, 0, 1])
        )

    bits = [sample(v) for v in [inside, stock_r, outside]]
    ans = [overlap(x, m) / x.volume for x, m in zip(bits, [part, stock, part])]
    assert min(ans) > 0.97, (theta, ans)
    return round(min(ans), 4)


def screen(tag, part, stock, angles, depth):
    vals = [overlap(part, move(stock, -g)) for g in GAPS]
    hit = overlap(part, move(stock, 0.05))
    assert max(vals) < EPS and hit > 0.02, (tag, vals, hit)
    radii = (11.3, 20.7) if tag.endswith("T40G") else (27.05, 29.35)
    coverage = [witness(part, stock, *radii, az, depth) for az in angles]
    return dict(
        system_plate=tag,
        approach_mm3=round(max(vals), 6),
        overtravel_mm3=round(hit, 5),
        witness_angles_deg=angles,
        material_fraction_min=min(coverage),
    )


def run(folder):
    rules = json.loads((ROOT / "catalog/mesh_registrations.json").read_text())
    stock = {
        u["plate"]: registered(folder, u)
        for u in rules
        if u["plate"] in ("T27", "T40G")
    }
    checks = []
    for k, angles, z in [
        ("T27", [70, 90, 105, 139, 170, 195, 215, 245, 270, 290], -1.7),
        ("T40G", [0, 66, 90, 112, 155, 205, 246, 270, 290, 339], 2.6),
    ]:
        part = move(
            mesh(ROOT / "library" / "tools" / k / "plate.stl"), -plane_z(family(k))
        )
        checks.append(screen("C05/" + k, part, stock[k], angles, z))
        if k == "T27":
            hard = [
                v
                for v in module_parts(family(k), stage(family(k)))
                if v["name"].startswith("agx_")
            ]
            assert len(hard) == 7
            values = {
                v["name"]: round(
                    overlap(stock[k], move(tri(v["shape"]), -plane_z(family(k)))), 6
                )
                for v in hard
            }
            assert max(values.values()) < EPS, values
            checks[-1]["stock_vs_installed_fasteners_mm3"] = values
        else:
            dims = family(k)
            entry = dims["spot"][1] - 14
            radial = entry - dims["nose"][0] / 2
            assert radial > 1
            checks[-1]["tip_to_core_radial_mm"] = round(radial, 4)
    conv = (
        stock["T27"]
        .copy()
        .apply_transform(
            tm.transformations.rotation_matrix(math.radians(60), [0, 0, 1])
        )
    )
    for tag, folder in [("R66", "direct"), ("S68", "manual")]:
        src = ROOT.parent / folder
        target = next((src / "cad").glob("*_T01.step"))
        meta = next(
            r
            for r in json.loads(
                (ROOT.parent / "manual/catalog.json").read_text(encoding="utf8")
            )
            if r["id"] == "T01"
        )
        from manual.parts import height

        part = move(tri(readstep(target)), height(meta))
        checks.append(
            screen(
                tag + "/T01",
                part,
                conv,
                [134, 160, 177, 200, 228, 256, 281, 300, 320, 346],
                -1.6,
            )
        )
    dest = ROOT / "results/piper_support.json"
    dest.write_text(
        json.dumps(dict(gaps_mm=GAPS, results=checks), indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )
    print("Passed", len(checks), "PiPER mounting paths")


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("folder", type=Path)
    run(arg.parse_args().folder)
