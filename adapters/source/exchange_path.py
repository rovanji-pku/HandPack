"""Check the C05 side modules against moving C04 receiver parts at nominal path samples."""

from stack_checks import *
from oem_check import intersect
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec


@lru_cache(3)
def obstacles(opened):
    rack = (
        at(cassette(), True, opened)
        | shapes(covers())
        | {"web": bay_web(), "back": bay_cover()}
    )
    return [(n, b, np.array(bbox(b).Get())) for n, b in rack.items()]


def probe(k):
    if k == "R50":
        parts = {k: riser()}
    elif k == "S63":
        parts = {k: spacer()}
    else:
        s = family(k)
        p = stage(s)
        parts = shapes((arm_components if s["side"] == "arm" else module_parts)(s, p))
    targets = [(a, p, np.array(bbox(p).Get())) for a, p in parts.items()]
    pose = [
        ("slide", y, 0.22, True)
        for y in [
            0,
            -3,
            -8,
            -13,
            -18,
            -25,
            -32,
            -39,
            -46,
            -53,
            -60,
            -70,
            -80,
            -95,
            -110,
            -125,
        ]
    ]
    pose += [("lift", -125, z, True) for z in [6, 16, 32, 48, 61]]
    if k.startswith("A") or k == "R50":
        pose += [("axial", 0, z, False) for z in [0.5, 2, 5, 10, 15, 23, 35, 48]]
    rows = []
    for stage_name, y, z, opened in pose:
        v = np.array([0, y, z])
        shift = gp_Trsf()
        shift.SetTranslation(gp_Vec(0, y, z))
        loc = TopLoc_Location(shift)
        checks = 0
        hit = 0.0
        names = []
        for a, m, b in targets:
            lo, hi = b[:3] + v, b[3:] + v
            for n, g, c in obstacles(opened):
                if (lo > c[3:]).any() or (hi < c[:3]).any():
                    continue
                checks += 1
                d = intersect(m.Moved(loc), g)
                if d > hit:
                    hit = d
                if d > 0.00005:
                    names.append(a + " / " + n)
        rows.append(
            [k, stage_name, y, z, int(opened), checks, round(hit, 7), " | ".join(names)]
        )
    return rows


def run():
    bad = []
    with ProcessPoolExecutor(3) as pool, (RES / "exchange_path.csv").open(
        "w", newline=""
    ) as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "family",
                "stage",
                "y_mm",
                "z_mm",
                "gates_open",
                "solid_pairs",
                "worst_overlap_mm3",
                "interference",
            ]
        )
        for rows in pool.map(probe, [*REGISTRY, "R50", "S63"]):
            w.writerows(rows)
            out.flush()
            err = [r for r in rows if r[-1]]
            bad += err
            print(rows[0][0], len(rows), len(err), err[:1], flush=True)
    if bad:
        raise SystemExit(f"Review {len(bad)} samples")


if __name__ == "__main__":
    run()
