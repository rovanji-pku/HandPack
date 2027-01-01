"""Compare the exposed AgileX arm meshes with the two direct interfaces."""

from pathlib import Path
import numpy as np
import csv, json, sys
from adapters.source.mesh_check import registered, gauge, move, overlap, CAT
from .parts import height, positions, ROOT
from .verify import load as classic
from direct.verify import load as rounded
from direct.parts import BY_ID
from direct.references import triangulated, radial_access

GAPS = (8, 4, 2, 1, 0.2, 0.05, 0.005)
EPS = 1.0e-4


def compare(folder, c, system):
    k = "A03" if c["plate"] == "A27" else "A04"
    p = BY_ID[k]
    assert p["clock"] == 0
    body = registered(folder, c)
    z = height(p) + p["spigot"][1]
    wrist = move(body, z)
    part = triangulated((classic if system == "S68" else rounded)(k))
    steps = [overlap(part, move(wrist, d)) for d in GAPS]
    stop = overlap(part, move(wrist, -0.05))
    probes = [gauge([[x, y, -0.1], [x, y, 2.4], 2.32]) for x, y in positions(p)]
    axes = max(overlap(q, body) for q in probes)
    assert len(probes) == 6 and all(
        abs(c["probes"][i][0][0] - t[0]) < 0.001
        and abs(c["probes"][i][0][1] - t[1]) < 0.001
        for i, t in enumerate(positions(p))
    )
    driver = (
        max([overlap(triangulated(bit), wrist) for bit in radial_access()])
        if system == "R66"
        else None
    )
    ok = max([*steps, axes, driver or 0]) < EPS and stop > 0.02
    return dict(
        system=system,
        plate=k,
        reference=c["id"],
        positions=len(GAPS),
        approach_max_mm3=round(max(steps), 7),
        overtravel_mm3=round(stop, 6),
        shafts_mm3=round(axes, 7),
        side_driver_mm3=round(driver, 7) if driver is not None else "",
        result="clear" if ok else "review",
    )


def main():
    cases = [
        v
        for v in json.loads((CAT / "mesh_registrations.json").read_text())
        if v["plate"] in ("A27", "A20")
    ]
    rows = []
    for c in cases:
        for sysid in ("R66", "S68"):
            row = compare(Path(sys.argv[1]), c, sysid)
            print(row, flush=True)
            rows.append(row)
    assert len(rows) == 10 and all(r["result"] == "clear" for r in rows)
    with (ROOT / "wrist-mesh.csv").open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
