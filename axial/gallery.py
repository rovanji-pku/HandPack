"""Display meshes in assembly coordinates. Reuse the published viewer format."""

import json, math
from .build import read
from .parts import *
from web.packing import SITE, asset, mesh
from handpack.kernel import mesh as tessellate


def shape(s, name, group, color):
    return mesh(*tessellate(s), name, group, color)


def plates():
    files = {}
    for k, p in BY_ID.items():
        q = shape(read(k), k, "master", "arm" if k[0] == "A" else "ivory")
        files[k] = asset("e66-" + k, [q], 500)
    hw = []
    for key, q in hardware().items():
        screw = key.startswith("M3")
        hw.append(
            shape(q, key, "bolt" if screw else "nut", "graph" if screw else "steel")
        )
    files["bolts"] = asset("e66-bolts", hw, 500)
    return files


if __name__ == "__main__":
    print(len(plates()), "sets exported")
