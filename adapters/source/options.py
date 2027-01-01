"""Check optional shoulder riser and ring. Cylinders are installation gauges, not arm meshes."""

from library import *
from stack_checks import neighbours


def run():
    a = family("A50")
    master = arm_components(a, stage(a))
    q = neighbours()
    d = shapes(master) | q
    r = check(riser(), "riser")
    g = LIB / "options"
    g.mkdir(exist_ok=True, parents=True)
    save(g / "R50_shoulder", r)
    test = {"R50": r}
    for i, (x, y) in enumerate(circle(25, 4, 79.5)):
        test["upperM6_" + str(i)] = offset(screw(2.96, 4.95, 3.7, 60.55, 15.7), x, y)
    test["pin"] = cyl(2.99, 66.5, 74, *xy(25, 124.5))
    c = pair_check(test | d, lambda a, b: a in d and b in d)
    assert not c["overlap"], c
    result = {"riser": c}
    # Set a conservative D88 cylinder on the arm face with the illustrated D31.5 pilot and bolt holes.
    for name, base, ang in [("direct", 19.0, 57.0), ("raised", 71.0, 79.5)]:
        proxy = cut(cyl(44, base, base + 68), cyl(15.75, base - 0.1, base + 4.8))
        proxy = drill(
            proxy,
            25,
            [ang + i * 90 for i in range(4)],
            cyl(3.0, base - 0.1, base + 8.8),
        )
        proxy = cut(proxy, cyl(3.01, base - 0.1, base + 6.2, *xy(25, ang + 45)))
        rr = pair_check(
            d | (test if name == "raised" else {}) | {"proxy": proxy},
            lambda a, b: "proxy" not in (a, b),
        )
        result[name] = rr
        print(name, rr, flush=True)
    assert not result["raised"]["overlap"]
    assert result["direct"]["overlap"]
    result["net_rise_mm"] = 52
    result["upper_rotation_deg"] = 22.5
    result["R50_mass_g_7075"] = round(volume(r) * 0.00281, 2)
    (RES / "riser.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    run()
