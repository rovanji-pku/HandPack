"""C04 common-side checks for clean C05 interfaces. No vendor bodies in this screen."""

from library import *
from handpack.suspension import bay_web, bay_cover
from handpack.dock import cassette, at
from handpack.trim import covers
from concurrent.futures import ProcessPoolExecutor


@lru_cache(None)
def neighbours():
    p = common_parts()
    st = assemble(p, "locked")
    bay = (
        at(cassette(), True, False)
        | shapes(covers())
        | {"backplate": bay_web(), "rear": bay_cover()}
    )
    return {**st, **bay}


def one(k):
    s = family(k)
    p = stage(s)
    module = (arm_components if s["side"] == "arm" else module_parts)(s, p)
    m = {k + "." + a["name"]: a["shape"] for a in module}
    old = neighbours()
    q = pair_check(old | m, lambda a, b: (a in old) == (b in old), eps=0.00005)
    b = bbox(compound(m.values())).Get()
    return {
        "part": k,
        "candidate_pairs": q["candidate_pairs"],
        "overlap": q["overlap"],
        "bounds": np.round(b, 4).tolist(),
    }


def run():
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = []
        for r in pool.map(one, REGISTRY):
            print(r["part"], r["candidate_pairs"], r["overlap"], flush=True)
            results.append(r)
    (RES / "station_checks.json").write_text(json.dumps(results, indent=1))
    # Opposite-side modules occupy separate Z intervals. The standard interpenetrating
    # pilots live in the common coupler and are already checked in the B-rep fit above.
    A = [q for q in results if q["part"].startswith("A")]
    T = [q for q in results if q["part"].startswith("T")]
    with open(RES / "pairings.csv", "w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["arm", "tool", "face_span_mm", "module_gap_bound_mm", "scope"])
        for a in A:
            for b in T:
                u, v = a["part"], b["part"]
                sep = a["bounds"][2] - b["bounds"][5]
                assert sep > 0
                w.writerow(
                    [
                        u,
                        v,
                        round(plane_z(family(u)) - plane_z(family(v)), 3),
                        round(sep, 4),
                        "common-side geometry only",
                    ]
                )
    assert not any(q["overlap"] for q in results)
    # Housing-only and hole gauges are retained in the mechanical matrix for review.


if __name__ == "__main__":
    run()
