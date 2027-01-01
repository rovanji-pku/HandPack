"""Check the registered wrist solid against the locked station and a raised alternative.

Each sampled pose keeps the hand in its bay. Only the specified terminal solid,
C04 receiver and skin are checked. Upstream links and moving cables are absent.
"""

from oem_check import *
from stack_checks import neighbours


@lru_cache(1)
def obstacle_parts():
    return {n: (a, bbox(a)) for n, a in neighbours().items() if bbox(a).Get()[5] > 18.9}


def run_case(job):
    folder, c = job
    k = c["plate"]
    h = plane_z(family(k))
    dig, b = getbody(folder, c["file"])
    if c["sha256"] != dig:
        raise ValueError("Wrong revision for " + c["file"])

    def collisions(case, height):
        m = orient(selected(b, case["solids"]), case)
        vals = []
        for step in [0.0, 6.0, 16.0, 32.0, 48.0]:
            arm = offset(m, z=height + step + 0.005)
            box0 = bbox(arm)
            for n, (g, bg) in obstacle_parts().items():
                if box0.IsOut(bg):
                    continue
                v = intersect(g, arm)
                if v > TOL:
                    vals.append([step, n, round(v, 5)])
        return vals

    hits = collisions(c, h)
    lift = None
    if k == "A50" and hits:
        lift = collisions(dict(c, roll=c["roll"] + 22.5), h + 52)
    return dict(
        id=c["id"],
        plate=k,
        nominal=hits,
        raised=lift,
        route="base" if not hits else ("R50" if lift == [] else "review"),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--jobs", type=int, default=2)
    opts = p.parse_args()
    ls = json.loads((CATALOG / "registrations.json").read_text(encoding="utf8"))
    cases = [v for v in ls if v["plate"].startswith("A")]
    with ProcessPoolExecutor(opts.jobs) as pool:
        rows = []
        for r in pool.map(run_case, [(opts.folder, c) for c in cases]):
            print(r["id"], r["route"], r["nominal"][:1], flush=True)
            rows.append(r)
    (RES / "wrist_clearance.json").write_text(json.dumps(rows, indent=1) + "\n")


CATALOG = ROOT / "catalog"
if __name__ == "__main__":
    main()
