"""Probe the actual E66 supports, in the OEM frame, with registered parts.

Run python -m axial.wrists PATH_TO_EXTERNAL_GEOMETRY. The conventional
C05 reference directory is shared with the other mounting studies.
"""

from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json, sys, math

from .parts import ROOT, BY_ID
from .verify import device_frame

sys.path.insert(0, str(ROOT.parent / "adapters/source"))
import palm_check, retained_check, o12_check, pro_check, socket_check, piper_check
from oem_check import getbody, orient
from mesh_check import move, registered
from trimesh.transformations import rotation_matrix

CATALOGUE = ROOT.parent / "adapters/catalog"


def cases():
    records = json.loads((CATALOGUE / "registrations.json").read_text(encoding="utf8"))
    db = {q["id"]: q for q in records}
    for ref in ("ry-h2-a1", "ry-h2-w0611", "ry-h6"):
        yield "retained", (db["full_" + ref + "-ring"], db[ref + "_2"])
        yield "bare", db["full_" + ref]
    for key in pro_check.PARTS:
        yield "pro", db[key]
    yield "skirt", db["omni1_0_nested"]
    for c in json.loads(
        (CATALOGUE / "mesh_registrations.json").read_text(encoding="utf8")
    ):
        if c["plate"] in socket_check.TOOL:
            yield "socket", c
        if c["plate"] == "T27":
            yield "converter", c


def test(job):
    folder, mode, c = job
    if mode == "retained":
        (row,) = retained_check.run_case((folder, *c), ("E66",))
        gaps = retained_check.GAPS
    elif mode == "bare":
        (row,) = palm_check.trial(folder, c, ("E66",))
        gaps = palm_check.GAPS
    elif mode == "pro":
        (row,) = pro_check.sample((folder, c), ("E66",))
        gaps = pro_check.GAPS
    elif mode == "skirt":
        digest, q = getbody(folder, c["file"])
        assert digest == c["sha256"]
        row = o12_check.check_system("E66", orient(q, c))
        row.update(reference=c["id"], supports=8)
        gaps = o12_check.GAPS
    elif mode == "socket":
        row = socket_check.installation(c, registered(folder, c), "E66")
        gaps = socket_check.GAPS
    elif mode == "converter":
        # The E66 holes on the arm-to-gripper converter have a 60-degree
        # clocking relative to the T27 registration. Stay off the four new
        # nut/driver cutouts at the outer wall. The inner rib continues through.
        stock = registered(folder, c).apply_transform(
            rotation_matrix(math.radians(60), [0, 0, 1])
        )
        part = move(piper_check.tri(device_frame("T01")), BY_ID["T01"]["height"])
        angles = [134, 148, 177, 200, 228, 239, 281, 300, 320, 334]
        row = piper_check.screen("E66/T01", part, stock, angles, -1.6)
        row.update(system="E66", reference=c["id"], plate="T01")
        gaps = piper_check.GAPS
    else:
        raise ValueError(mode)
    row.update(trial=mode, clock_deg=BY_ID[row["plate"]]["clock"], gaps_mm=gaps)
    print(mode, row["plate"], row.get("material_fraction_min"), flush=True)
    return row


def main():
    assert __debug__
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(test, [(folder, *case) for case in cases()]))
    assert len(rows) == 13
    (ROOT / "wrists.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(
        len(rows),
        "installed wrists,",
        sum(len(q["gaps_mm"]) for q in rows),
        "axial samples",
    )


if __name__ == "__main__":
    main()
