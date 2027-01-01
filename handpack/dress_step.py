"""Static reference position for the two leads, including flex saddles and fixed termination.
The native arm geometry remains in the separate local viewer. This STEP uses the simulation world frame.
"""

from .saddles import *
from .scene import *
from .assembly_step import Assembly, COLS
from .cartridge import c04, rear_cap
import json


def export():
    pose = 690
    b = np.load(VIEW / "leads.npz")["routes"][pose].astype(float)
    a = json.load(open(PACKAGE / "evidence/poses/arm.json"))
    q = json.load(open(PACKAGE / "evidence/poses/trace.json"))["frames"]
    M = physical(q[pose], a[pose])
    p = pieces()
    s = Assembly()
    root = s.group("HandPack C04 / RM75-B / external dress pack")
    group = {}
    COLS.update(dict(belt="344654", cableP="283744", cableN="1c6170"))
    for item in p + c04("M"):
        k = item["group"] if item in p else "w"
        if k not in group:
            g = s.group("Body / " + k)
            s.inst(root, g)
            group[k] = g
        matrix = M[k]
        s.inst(
            group[k],
            s.part(
                item["name"],
                matmove(item["shape"], matrix[:3, :3], matrix[:3, 3]),
                item["color"],
            ),
        )
    for j, (n, r) in enumerate([("cableP", 3.96), ("cableN", 3.36)]):
        pts = b[j, ::4]
        curve = cable_shape(pts, r)
        s.inst(root, s.part(n, curve, n))
        print("solid sweep", n, round(volume(curve) / (np.pi * r**2), 3), flush=True)
    path = DRESS / "C04_arm_dressing.step"
    s.write(path)
    h = readstep(path)
    ok = BRepCheck_Analyzer(h).IsValid()
    print("valid", ok, solids(h), flush=True)
    assert ok and solids(h) == 47
    (RES / "dress_pose.json").write_text(
        json.dumps(
            dict(frame=pose, time_s=q[pose][0], solids=solids(h), valid=ok), indent=1
        )
    )
    # Cap of identical attachment pitch for a deeper plug. Use only if required by the measured shell.
    save(DRESS / "B09_allow_6mm_more_depth", rear_cap(extra_depth=6.0))


if __name__ == "__main__":
    export()
