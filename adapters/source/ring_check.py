"""Insertion and radial access checks for the nested C05 faces. Millimetres."""

from oem_check import *
from access import audit_paths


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
        json.dumps(dict(seating=rows, paths=audit_paths(export=False)), indent=1) + "\n"
    )


if __name__ == "__main__":
    main()
