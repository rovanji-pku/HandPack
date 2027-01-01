"""Insertion and radial access checks for the nested C05 faces. Millimetres."""

from oem_check import *
from assembly import write_groups
from access import gauge, RADIAL


def sweep(c, body):
    k = c["plate"]
    part = plate_for(k)
    z = plane_z(family(k))
    gaps = [12, 8, 5, 3, 1, 0.25, 0.005]
    clearance = [intersect(part, offset(body, z=z - gap)) for gap in gaps]
    stop = intersect(part, offset(body, z=z + 0.05))
    assert max(clearance) < TOL and stop > 0.02, (c["id"], clearance, stop)
    return dict(
        reference=c["id"],
        plate=k,
        steps=len(gaps),
        worst_mm3=round(max(clearance), 7),
        stop_mm3=round(stop, 5),
    )


def run_case(job):
    d, c = job
    sha, b = getbody(d, c["file"])
    assert sha == c["sha256"]
    return sweep(c, orient(selected(b, c.get("solids")), c))


def audit_paths():
    # These are passages from the exterior up to the original seating surface.
    # No tool screw length is inferred from a transverse counterbore.
    rows = []
    for k in ["T30R", "T32R"]:
        q = plate_for(k)
        s = family(k)
        z = plane_z(s)
        tab = {"Seat": [item(k, q, "master", "tool")], "Access gauges": []}
        if k == "T30R":
            for i, a in enumerate(s["angles"]):
                axis = z - s["station"]
                tab["Access gauges"].append(
                    item(
                        "Driver" + str(i),
                        rot(xcyl(3.50, 17.0, 45.0, 0.0, axis), a),
                        "driver",
                        "amber",
                        "envelope",
                    )
                )
            tab["Access gauges"].append(
                item(
                    "Cable exit",
                    box(-5.9, -32, z - 8.25, 11.8, 30.0, 8.0),
                    "exit",
                    "placeholder",
                    "envelope",
                )
            )
        else:
            for i, (sh, bit, _, _) in enumerate(gauge(s, RADIAL[k])):
                tab["Access gauges"] += [
                    item("Driver" + str(i), bit, "driver", "placeholder", "envelope"),
                    item("Fastener" + str(i), sh, "gauge", "amber", "envelope"),
                ]
            tab["Access gauges"].append(
                item(
                    "Cable passage",
                    cyl(9.4, z - 0.1, CH + 0.1),
                    "exit",
                    "placeholder",
                    "envelope",
                )
            )
        check0 = pair_check({p["name"]: p["shape"] for v in tab.values() for p in v})
        assert not check0["overlap"], check0
        write_groups(tab, LIB / "access" / (k + ".step"))
        rows.append(dict(plate=k, axes=len(s["angles"]), **check0))
    return rows


def main():
    folder = Path(sys.argv[1])
    tasks = json.loads((ROOT / "catalog/registrations.json").read_text(encoding="utf8"))
    with ProcessPoolExecutor(3) as p:
        rows = list(
            p.map(
                run_case,
                [
                    (folder, c)
                    for c in tasks
                    if c["plate"] in ("T30R", "T32R", "T26", "T26L", "T34")
                ],
            )
        )
    (RES / "ring_checks.json").write_text(
        json.dumps(dict(seating=rows, paths=audit_paths()), indent=1) + "\n"
    )


if __name__ == "__main__":
    main()
