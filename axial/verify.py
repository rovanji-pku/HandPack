"""E66 acceptance on STEP files, including fasteners, installation and clocking.
The device bodies and spring rack are deliberately separate from the manual joint.
"""

import csv
from .build import *
from .parts import *
from manual.verify import overlap
from functools import lru_cache
import itertools, math
from handpack.kernel import pair_check

EPS = 1e-4


@lru_cache(None)
def load(k):
    return read(k)


def device_frame(k):
    """Undo only the E66 clock for tests in original device coordinates."""
    return rot(load(k), -BY_ID[k]["clock"])


def plate_test(k):
    p = BY_ID[k]
    a = load(k)
    machine = hardware()
    arm = p["side"] == "arm"
    errors = {}

    def limit(name, amount, maxv=EPS):
        if amount > maxv:
            errors[name] = round(amount, 7)

    def lower(name, x, lo=0.001):
        if x < lo:
            errors[name] = round(x, 7)

    body = tm.load(PRINT / (stem(p) + ".stl"), force="mesh", process=True)
    assert (
        body.is_volume
        and body.body_count == 1
        and abs(body.volume / precise(a) - 1) < 0.003
    )
    max_r = max(math.hypot(float(x), float(y)) for x, y, _ in body.vertices)
    limit("OD", abs(max_r - max(p["diameter"] / 2, R + EAR)), 0.04)
    collisions = pair_check({k: a, **machine}, eps=EPS)
    if collisions["overlap"]:
        errors["hardware"] = collisions["overlap"]
    # Only the four concentric pilots may cross Z=0. Test against the
    # actual STEP to catch even an unexpected protruding device feature.
    region = box(-60, -60, -25.01, 120, 120, 25.0)
    if arm:
        for i, ang in enumerate(ANGLES):
            region = cut(region, site(pilot(i), ang))
    else:
        region = box(-60, -60, 0.01, 120, 120, 25)
    limit("off_face", overlap(region, a))
    sites = []
    axes = []
    legal = []
    for i, theta in enumerate(ANGLES):
        shaft = site(cyl(1.5, -24, 10), theta)
        u = overlap(a, shaft)
        axes.append(u)
        limit("shank/" + str(i), u)
        if arm:
            gauge = site(nut_blank(NUT_AF, NUT_PLANE, 22), theta)
            bearing = overlap(a, site(offset(nut(), z=-0.025), theta)) / 0.025
        else:
            gauge = site(cyl(HEAD_R, -55, HEAD_PLANE), theta)
            bearing = (
                overlap(a, site(cyl(HEAD_R, HEAD_PLANE, HEAD_PLANE + 0.025), theta))
                / 0.025
            )
        w = overlap(a, gauge)
        limit("entry/" + str(i), w)
        axes.append(w)
        lower("bearing/" + str(i), bearing, 15.0 if arm else 14.1)
        sites.append(bearing)
    # Measure native head access in the original unclocked device frame.
    local = rot(a, -p["clock"])
    b = local if arm else native.mirror_z(local)
    h = p["height"]
    d = p["m"]
    limit("through_window", overlap(b, cyl(p["bore"] / 2 - 0.02, -12, h + 19)))
    if "drive" in p:
        dr = p["drive"]
        z = h + dr["z"]
        for j, theta in enumerate(dr["angles"]):
            rad = dr.get("begin", 1)
            limit(
                "native_radial/" + str(j),
                overlap(b, rot(xcyl(d / 2, rad, 37, 0, z), theta)),
            )
            if "pocket" in dr:
                af, nt = native.NUT[d]
                seat = dr["pocket"][1]
                captive = turn(native.hexagon(af, seat - nt, seat), (0, 1, 0), 90)
                for r in [0.0, 2.0, 7.0, 13.0]:
                    limit(
                        "square_feed/" + str(j),
                        overlap(b, rot(offset(captive, z=z + r), theta)),
                    )
                lower(
                    "native_backstop/" + str(j),
                    overlap(b, rot(offset(captive, x=0.15, z=z), theta)),
                )
            if "seat" in dr:
                seat = dr["seat"][0]
                r = {2.5: 2.25, 3: 2.75, 4: 3.5}[d]
                limit(
                    "native_driver/" + str(j),
                    overlap(b, rot(xcyl(r, seat, 54, 0, z), theta)),
                )
                lower(
                    "native_shoulder/" + str(j),
                    overlap(b, rot(xcyl(r, seat - 0.15, seat, 0, z), theta)),
                )
    elif p["mode"] == "radial":
        for j, theta in enumerate([45, 135, 225, 315]):
            z = h + p["sleeve"] - 4.10
            limit(
                "native_radial/" + str(j),
                overlap(b, rot(xcyl(1.5, 16.6, 24.6, 0, z), theta)),
            )
            limit(
                "native_driver/" + str(j),
                overlap(b, rot(xcyl(2.75, 24.6, 54, 0, z), theta)),
            )
            lower(
                "native_stop/" + str(j),
                overlap(b, rot(xcyl(2.75, 24.45, 24.6, 0, z), theta)),
            )
    else:
        for j, (x, y) in enumerate(native.positions(p)):
            limit("shaft/" + str(j), overlap(b, cyl(d / 2, -12, h + 15, x, y)))
            if p["mode"] == "socket":
                r = {2: 1.9, 2.5: 2.25, 3: 2.75, 4: 3.5, 6: 5.0, 8: 6.5}[d]
                seat = d + 0.5
                u = cyl(r, -14, seat, x, y)
            else:
                af, nt = native.NUT[d]
                seat = nt + native.nut_gap(p)
                u = offset(rot(native.hexagon(af, -12, seat), p["nut_clock"]), x, y)
            limit("head/" + str(j), overlap(b, u))
            shoulder = overlap(b, offset(u, z=0.1)) / 0.1
            lower("bearing area/" + str(j), shoulder, 2)
            legal.append(shoulder)
    for j, (x, y, diam, depth) in enumerate(p.get("pins", [])):
        t = h + p.get("spigot", [0, 0])[1]
        limit("pin/" + str(j), overlap(b, cyl(diam / 2, t - depth, t + 1, x, y)))
        lower(
            "pin_floor/" + str(j),
            overlap(b, cyl(diam / 2, t - depth - 0.2, t - depth, x, y)),
        )
    return dict(
        id=k,
        max_radius=round(max_r, 3),
        projected_seat_area_mm2=round(min(sites), 3),
        max_driver_mm3=round(max(axes), 6),
        native_min_seat_mm2=round(min(legal), 3) if legal else "",
        errors=errors,
    )


def mate(pair):
    a, t = pair
    p = load(a)
    q = load(t)
    hit = overlap(p, q)
    return [a, t, round(hit, 6), "clear" if hit < EPS else "review"]


def sample(k):
    a, t = (load(k), load("T02")) if k[0] == "A" else (load("A01"), load(k))
    hits = [
        overlap(offset(a, z=d), t)
        for d in [8, 4, 2.5, 2.1, 1.6, 1.25, 0.6, 0.2, 0.05, 0.005]
    ]
    stop = overlap(offset(a, z=-0.05), t)
    wrong = [overlap(a, rot(t, ang)) for ang in [90, 180, 270]]
    return [k, round(max(hits), 6), round(stop, 3), *[round(n, 3) for n in wrong]]


def main():
    assert __debug__, "Verification requires assertions"
    keys = list(BY_ID)
    if sys.argv[1:]:
        keys = sys.argv[1:]
    with ProcessPoolExecutor(3) as pool:
        reports = []
        for row in pool.map(plate_test, keys):
            reports.append(row)
            print("PART", row["id"], row["errors"] or "ok", flush=True)
        if sys.argv[1:]:
            for row in reports:
                assert not row["errors"], row
            return
        (ROOT / "checks.json").write_text(json.dumps(reports, indent=1) + "\n")
        pairs = list(
            itertools.product(
                [x for x in keys if x[0] == "A"], [x for x in keys if x[0] == "T"]
            )
        )
        with (ROOT / "pairs.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["arm", "tool", "overlap_mm3", "result"])
            res = []
            for item in pool.map(mate, pairs):
                w.writerow(item)
                res.append(item)
        with (ROOT / "paths.csv").open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                [
                    "family",
                    "worst_mm3",
                    "overtravel_mm3",
                    "wrong90_mm3",
                    "wrong180_mm3",
                    "wrong270_mm3",
                ]
            )
            sweeps = list(pool.map(sample, keys))
            w.writerows(sweeps)
    for item in reports:
        assert not item["errors"], item
    for item in res:
        assert item[-1] == "clear", item
    for item in sweeps:
        assert item[1] < EPS and min(item[2:]) > 0.1, item
    print(
        len(reports),
        "assemblability checks",
        len(res),
        "pairs,",
        len(sweeps),
        "pose sweeps",
    )


if __name__ == "__main__":
    main()
