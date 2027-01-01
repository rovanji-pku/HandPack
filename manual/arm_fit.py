"""Independent nominal shoulder and bolt gauges. The gauges are not full robot models."""

import csv, math
from handpack.kernel import cyl, cut, offset, compound, xy
from .verify import load, overlap
from .build import BY_ID
from .parts import ROOT

# Gauge OD, bore, guaranteed depth used in this model, pitch, count, phase,
# threaded diameter, index XYZ (diameter last), seat Z. Use separate UR/ROKAE
# and large/small wrist checks when comparing to a real unit.
GAUGES = {
    "A01": (57, 18, 2.5, 49, 6, 0, 4, (*xy(24.5, 45), 4), 11),
    "A02": (49, 10, 2, 41, 6, 30, 4, (*xy(20.5, 285), 4), 11),
    "A03": (35, 0, 0, 27, 6, 0, 3, None, 12.5),
    "A04": (27, 0, 0, 20, 6, 0, 3, None, 12.5),
    "A05": (63, 31.5, 6.2, 50, 4, 45, 6, (0, -25, 6), 11),
    "A06": (63, 31.5, 2, 50, 4, 45, 6, (25, 0, 6), 11),
    "A07": (100, 50, 6, 80, 6, 0, 8, (0, -40, 8), 14),
    "A08": (75, 31.5, 6, 50, 4, 45, 6, (25, 0, 6), 11),
    "A09": (62, 18, 3.5, 49, 6, 0, 4, None, 11),
}


def check(k):
    od, bore, depth, pcd, n, a, m, pin, z = GAUGES[k]
    device = cyl(od / 2, 0, 12)
    if bore:
        device = cut(device, cyl(bore / 2, -1, depth))
    p = load(k)
    clearance = overlap(p, offset(device, z=z + 0.005))
    bearing = overlap(p, offset(device, z=z - 0.05))
    assert clearance < 1e-4 and bearing > 1, (k, clearance, bearing)
    centers = [xy(pcd / 2, a + 360 * i / n) for i in range(n)]
    if k == "A08":
        centers.extend([(0, -31.5), (0, 31.5)])
    for x, y in centers:
        assert overlap(p, cyl(m / 2, -1, z + 1, x, y)) < 1e-4, k
        assert overlap(p, cyl((m + 0.9) / 2, z - 2, z, x, y)) > 0.6, k
    if pin:
        x, y, d = pin
        assert overlap(p, cyl(d / 2, z - 3, z + 1, x, y)) < 1e-4
        assert overlap(p, cyl((d + 1) / 2, z - 2, z, x, y)) > 0.5
    return [k, len(centers), z, od, bore, depth, round(clearance, 5), round(bearing, 3)]


if __name__ == "__main__":
    rows = []
    for k, p in BY_ID.items():
        if p["side"] != "arm":
            continue
        evidence = check(k)
        for model in p["models"]:
            rows.append([model] + evidence)
    with (ROOT / "arm-gauges.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "model",
                "plate",
                "fasteners",
                "seat_z_mm",
                "test_face_od_mm",
                "bore_mm",
                "test_depth_mm",
                "nominal_intrusion_mm3",
                "overtravel_mm3",
            ]
        )
        w.writerows(rows)
    print(len(rows), "model entries on", len(GAUGES), "nominal wrist gauges")
