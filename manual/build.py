"""Run python -m manual.build at repository root."""

from concurrent.futures import ProcessPoolExecutor
import json
import re
import trimesh
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps


def volume(s):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, props, 1e-8)
    return props.Mass()


from handpack.kernel import (
    offset,
    turn,
    write_step,
    stl,
    readstep,
    check,
    common,
    box,
    bbox,
    solids,
)
from .parts import ROOT, PROFILES, EARS, plate, hardware, height

CAD = ROOT / "cad"
PRINT = ROOT / "print"
BY_ID = {p["id"]: p for p in PROFILES}
EXAMPLE = ROOT / "RealMan_RM75-B__Unitree_Dex3-1_Right__S68.step"


def file_stem(k):
    if k in {"fit-arm", "fit-tool"}:
        return k
    return BY_ID[k]["file"]


def label_step(path, labels):
    """Give Open CASCADE's unnamed products readable names in CAD trees."""
    text = path.read_bytes().decode("ascii")
    names = iter(labels)

    def rename(match):
        name = next(names)
        if not re.fullmatch(r"[a-zA-Z0-9_. -]+", name):
            raise ValueError(name)
        return f"PRODUCT('{name}',\n  '{name}',"

    result, count = re.subn(
        r"PRODUCT\('Open CASCADE STEP translator [^']+',\s*'[^']+',", rename, text
    )
    assert count == len(labels), path
    path.write_bytes(result.encode("ascii"))


def example_names(a, t):
    return [file_stem(a), file_stem(t)] + [
        f"{name} {i}"
        for name in ("M4 x 20 socket screw", "M4 washer", "M4 nut")
        for i in range(1, 5)
    ]


def export(p):
    k = p["id"]
    s = plate(p)
    coupon = k.startswith("fit")
    if coupon:
        s = check(common(s, box(-50, 23, -20, 100, 24, 40)), k)
    path = CAD / (file_stem(k) + ".step")
    write_step(path, [s])
    label_step(path, [file_stem(k)])
    back = check(readstep(path), k)
    vol = volume(s)
    assert abs(volume(back) - vol) < 0.001, k
    # Only rigid transforms for printing. Preserve the handedness of OEM patterns.
    flip = p["side"] == "arm" or (
        not coupon
        and any(
            key in p
            for key in ("stop", "spigot", "sleeve", "register", "socket_post", "nest")
        )
    )
    bed = turn(s, (1, 0, 0), 180) if flip else s
    x0, y0, z0, x1, y1, z1 = bbox(bed).Get()
    bed = offset(bed, -(x0 + x1) / 2, -(y0 + y1) / 2, -z0)
    path = PRINT / (file_stem(k) + ".stl")
    stl(path, bed)
    m = trimesh.load(path, force="mesh")
    assert m.is_volume and m.body_count == 1 and abs(m.volume / vol - 1) < 0.002, k
    return dict(
        id=k,
        cc=round(vol / 1000, 2),
        triangles=len(m.faces),
        bed="joint" if flip == (p["side"] == "tool") else "device",
        height=height(p),
    )


def assembly(a, t):
    shapes = [readstep(CAD / (file_stem(k) + ".step")) for k in (a, t)]
    shapes.extend(offset(part, x, y) for part in hardware().values() for x, y in EARS)
    path = EXAMPLE
    write_step(path, shapes)
    label_step(path, example_names(a, t))
    assert solids(readstep(path)) == 14


def main():
    CAD.mkdir(exist_ok=True)
    PRINT.mkdir(exist_ok=True)
    jobs = PROFILES + [
        dict(BY_ID["A03"], id="fit-arm"),
        dict(BY_ID["T01"], id="fit-tool"),
    ]
    # The coupon is the full-width keyed edge, trimmed clear of all native features.
    jobs[-2].pop("spigot", None)
    for key in ("stop", "register"):
        jobs[-1].pop(key, None)
    jobs[-1]["waist"] = 29
    with ProcessPoolExecutor(4) as pool:
        details = list(pool.map(export, jobs))
    (ROOT / "sizes.json").write_text(
        json.dumps(details, indent=2) + "\n", encoding="utf8"
    )
    assembly("A01", "T02")
    print(len(details), "single-solid STEP and printable meshes exported")


if __name__ == "__main__":
    main()
