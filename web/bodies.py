"""Turn the licensed manufacturer descriptions into independent visual references.

The adapter data and the supplier display meshes have distinct coordinate frames.
No robot commands, joint control loop or collision model are produced here.
"""

from __future__ import annotations
import argparse, hashlib, re, os
from pathlib import Path
from functools import lru_cache
from xml.etree import ElementTree as xml
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial.transform import Rotation
import yaml, trimesh as tm
import fast_simplification as fs
from packing import ROOT, SITE, asset, mesh, json

META = json.loads((ROOT / "web/assets.json").read_text(encoding="utf8"))
I = np.eye(4)


def nums(s):
    return np.fromstring(s, sep=" ")


def pose(r, p):
    q = I.copy()
    q[:3, :3] = Rotation.from_euler("xyz", r).as_matrix()
    q[:3, 3] = np.array(p) * 1000.0
    return q


def transform(v, q):
    return v @ q[:3, :3].T + q[:3, 3]


def origin(j):
    o = j.find("origin")
    if o is None:
        return I.copy()
    return pose(nums(o.get("rpy", "0 0 0")), nums(o.get("xyz", "0 0 0")))


def xyz(d):
    return pose(
        [d.get(k, 0.0) for k in ["roll", "pitch", "yaw"]],
        [d.get(k, 0.0) for k in "xyz"],
    )


def location(folder, f):
    p = (folder / f).resolve()
    assert folder.resolve() in p.parents
    return p


def check(folder, f):
    p = location(folder, f)
    assert hashlib.sha256(p.read_bytes()).hexdigest() == META["blobs"][f][1], f
    return p


def dae(file):
    root = xml.parse(file).getroot()
    for e in root.iter():
        e.tag = e.tag.rsplit("}", 1)[-1]
    assert root.findtext("asset/up_axis") == "Z_UP", file
    unit = float(root.find("asset/unit").get("meter"))
    db = {}
    for g in root.findall("library_geometries/geometry"):
        m = g.find("mesh")
        source = m.find("vertices/input[@semantic='POSITION']").get("source")[1:]
        values = m.find("source[@id='" + source + "']/float_array")
        if not values.text:
            assert values.get("count") == "0"
            continue
        v = nums(values.text).reshape(-1, 3)
        faces = []
        for e in m.findall("triangles") + m.findall("polylist"):
            if e.find("vcount") is not None:
                assert np.all(nums(e.findtext("vcount")) == 3)
            offset = max(int(s.get("offset", 0)) for s in e.findall("input")) + 1
            base = int(e.find("input[@semantic='VERTEX']").get("offset", 0))
            for j in e.findall("p"):
                faces.append(
                    np.fromstring(j.text, dtype="int32", sep=" ")
                    .reshape(-1, offset)[:, base]
                    .reshape(-1, 3)
                )
        if faces:
            db[g.get("id")] = (v, np.vstack(faces))
    parts = []

    def walk(nd, parent):
        q = parent.copy()
        for child in nd:
            tag = child.tag
            if tag == "matrix":
                q = q @ nums(child.text).reshape(4, 4)
            if tag == "translate":
                off = I.copy()
                off[:3, 3] = nums(child.text)
                q = q @ off
            if tag == "rotate":
                a = nums(child.text)
                turn = I.copy()
                turn[:3, :3] = Rotation.from_rotvec(
                    a[:3] * np.deg2rad(a[3])
                ).as_matrix()
                q = q @ turn
            if tag == "scale":
                q = q @ np.diag([*nums(child.text), 1])
            if tag == "instance_geometry":
                if child.get("url")[1:] not in db:
                    continue
                v, f = db[child.get("url")[1:]]
                parts.append(tm.Trimesh(transform(v, q) * unit, f, process=False))
            if tag == "node":
                walk(child, q)

    walk(root.find("library_visual_scenes/visual_scene"), I)
    assert parts, file
    return tm.util.concatenate(parts)


@lru_cache(25)
def read_mesh(folder, key):
    file = check(folder, key)
    if file.suffix.lower() == ".fbx":
        # G1 FBX local dimensions need the cm-to-m import compensated after Blender.
        with np.load(file.with_suffix(".npz")) as geo:
            m = tm.Trimesh(geo["v"] * 100, geo["f"], process=False)
    elif file.suffix.lower() == ".dae":
        m = dae(file)
    elif file.suffix.lower() == ".obj":
        # The geometry is sufficient. No material or network resolution during import.
        m = tm.load(file, force="mesh", process=False, skip_materials=True)
    else:
        m = tm.load(file, force="mesh", process=False)
    m.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=8)
    m.remove_unreferenced_vertices()
    return m


def limits(j):
    lim = j.find("limit")
    if lim is None:
        return (0.0, 0.0)
    return tuple(float(lim.get(k, "0")) for k in ["lower", "upper"])


def step(jname, parent, child, offset, axis, kind, lo, hi, mimic=None):
    n = np.linalg.norm(axis)
    axis = np.asarray(axis) / n if n else np.array([0.0, 0.0, 1.0])
    return dict(
        name=jname,
        parent=parent,
        child=child,
        at=np.round(offset[:3, 3], 6).tolist(),
        q=Rotation.from_matrix(offset[:3, :3]).as_quat().round(8).tolist(),
        axis=np.round(axis, 8).tolist(),
        kind=kind,
        lo=lo,
        hi=hi,
        mimic=mimic,
    )


def urdf(folder, rec):
    r = xml.parse(check(folder, rec["description"])).getroot()
    vis = []
    joints = []
    if rec["description"] == "robotiq6/70.xacro":
        r = r.find(".//{*}macro")

    def usable(k):
        if rec.get("subtree") == "right_arm":
            return bool(re.match("right_(shoulder|elbow|wrist)", k))
        if rec.get("subtree") == "ag_arm":
            return k.startswith("arm_r")
        return True

    for link in r.findall("link"):
        if not usable(link.get("name")):
            continue
        for visual in link.findall("visual"):
            g = visual.find("geometry/mesh")
            if g is None:
                continue
            f = rec["files"][g.get("filename")]
            q = origin(visual)
            q[:3, :3] = q[:3, :3] @ np.diag(nums(g.get("scale", "1 1 1")))
            vis.append((link.get("name"), f, q))
    for j in r.findall("joint"):
        kind = j.get("type")
        c = j.find("child").get("link")
        if not usable(c):
            continue
        a = j.find("axis")
        ax = nums(a.get("xyz")) if a is not None else [1.0, 0.0, 0.0]
        ref = j.find("mimic")
        m = None
        if ref is not None:
            m = [
                ref.get("joint"),
                float(ref.get("multiplier", 1)),
                float(ref.get("offset", 0)),
            ]
        lo, hi = limits(j)
        joints.append(
            step(
                j.get("name"),
                j.find("parent").get("link"),
                c,
                origin(j),
                ax,
                kind,
                lo,
                hi,
                m,
            )
        )
    return vis, joints


def yaml_data(folder, key):
    s = check(folder, key).read_text(encoding="utf8")
    s = re.sub(r"!degrees\s+(-?[\d.]+)", lambda v: str(np.deg2rad(float(v[1]))), s)
    return yaml.safe_load(s)


def franka(folder, rec):
    vis = []
    joints = []
    if rec["ids"][0].startswith("tool"):
        vis.append(("hand", rec["files"]["hand"], I))
        for i in [1, 2]:
            key = "finger" + str(i)
            joints.append(
                step(
                    key,
                    "hand",
                    key,
                    pose([0, 0, (i - 1) * np.pi], [0, 0, 0.0584]),
                    [0, 1, 0],
                    "prismatic",
                    0,
                    0.04,
                )
            )
            vis.append((key, rec["files"]["finger"], I))
        return vis, joints
    cfg = yaml_data(folder, rec["description"])
    for i in range(8):
        key = f"link{i}"
        r = I if i != 7 else pose([0.0, 0.0, np.pi / 4], [0, 0, 0])
        vis.append((key, rec["files"][key], r))
        if i > 0:
            mat = xyz(cfg["joint" + str(i)]["kinematic"])
            joints.append(
                step(
                    "joint" + str(i),
                    f"link{i-1}",
                    key,
                    mat,
                    [0, 0, 1],
                    "revolute",
                    -3.14,
                    3.14,
                )
            )
    return vis, joints


def ur(folder, rec):
    cfg = yaml_data(folder, rec["description"])["kinematics"]
    items = yaml_data(folder, rec["visual"])["mesh_files"]
    vis = []
    joints = []
    prev = ""
    for k in [
        "base",
        "shoulder",
        "upper_arm",
        "forearm",
        "wrist_1",
        "wrist_2",
        "wrist_3",
    ]:
        item = items[k]
        visual = item["visual"]["mesh"]
        vis.append((k, rec["files"][visual["path"]], xyz(item["mesh_offset"])))
        if prev:
            joints.append(
                step(k, prev, k, xyz(cfg[k]), [0, 0, 1], "revolute", -6.283, 6.283)
            )
        prev = k
    return vis, joints


def xarm(folder, rec):
    cfg = yaml_data(folder, rec["description"])["kinematics"]
    vis = [("base", rec["files"]["link_base"], I)]
    joints = []
    prev = "base"
    for i, (name, location) in enumerate(cfg.items(), 1):
        key = f"link{i}"
        joints.append(
            step(name, prev, key, xyz(location), [0, 0, 1], "revolute", -3.14, 3.14)
        )
        vis.append((key, rec["files"][key], I))
        prev = key
    return vis, joints


def rg140(folder, rec):
    # Dimensions and reflection axes from robotiq_2f_140.xacro. The same four meshes appear twice.
    check(folder, rec["description"])
    vis = [("base", rec["files"]["base_link"], I)]
    joints = []
    for side, sg in [("left", 1), ("right", -1)]:

        def put(item, parent, pos, rpy, axis, ratio):
            link = side + "_" + item
            vis.append((link, rec["files"][item], I))
            kind = "fixed" if ratio == 0 else "revolute"
            mimic = (
                None
                if item == "outer_knuckle" and sg == 1
                else (["left_outer_knuckle", ratio, 0] if ratio else None)
            )
            joints.append(
                step(
                    link,
                    parent,
                    link,
                    pose(rpy, pos),
                    [axis, 0, 0],
                    kind,
                    -0.72,
                    0.7,
                    mimic,
                )
            )

        r = [np.pi / 2 + 0.725, 0, 0 if sg == 1 else np.pi]
        put("outer_knuckle", "base", [0, -sg * 0.030601, 0.054905], r, -sg, sg)
        put(
            "outer_finger",
            side + "_outer_knuckle",
            [0, 0.01821998610742, 0.0260018192872234],
            [0, 0, 0],
            1,
            0,
        )
        put("inner_knuckle", "base", [0, -sg * 0.0127, 0.06142], r, 1, -1)
        put(
            "inner_finger",
            side + "_outer_finger",
            [0, 0.0817554015893473, -0.0282203446692936],
            [-0.725, 0, 0],
            1,
            1,
        )
    return vis, joints


def keyframes(rec, joints):
    vendor = rec["vendor"]
    arm = rec["ids"][0].startswith("arm")
    turns = [j for j in joints if j["kind"] != "fixed"]
    n = len(turns)
    if arm:
        if vendor == "rokae_ros":
            low = [-0.15, -0.3, -1.65, 0, -0.92, 0.18]
            high = [0.55, 0.04, -1.43, 0.16, -0.7, 0.24]
        elif vendor == "xarm6" and n == 7:
            low = [0, -0.14, 0, 0.92, 0, 0.97, 0]
            high = [0.5, 0.26, 0, 1.3, 0, 0.8, 0.2]
        elif vendor == "xarm6" and n == 6:
            low = [0, -0.38, -0.83, 0, 1.18, 0.05]
            high = [0.6, 0.09, -1.16, 0.1, 1.31, 0.2]
        elif vendor == "xarm6":
            low = [0, -0.35, -1.0, 1.21, 0]
            high = [0.6, 0.18, -1.2, 1.4, 0.24]
        elif vendor == "agig1":
            low = [0.1, 0.4, 0, 0.86, 0, 0.37, 0]
            high = [-0.31, 0.64, 0.1, 1.2, 0.1, 0.1, 0]
        elif rec.get("subtree") == "right_arm":
            low = [0.1, -0.23, 0, 0.4, 0, 0.1, 0]
            high = [-0.63, -0.51, 0.2, -0.15, 0.1, 0.3, 0]
        elif vendor == "franka":
            low = [-0.4, -0.7, 0.1, -2.0, -0.1, 1.34, 0.6]
            high = [0.28, -0.27, 0.12, -1.65, 0.0, 1.53, 0.28]
        elif vendor == "ur":
            low = [0, -1.31, 1.53, -1.73, -1.47, 0]
            high = [0.46, -1.12, 1.07, -1.38, -1.6, 0.2]
        elif vendor == "piper" and n == 7:
            low = [0.1, -0.28, 0.21, 1.24, 0.0, -0.47, 0]
            high = [0.5, 0.23, 0, 1.14, 0.04, -0.8, 0]
        elif vendor in ("unitree", "piper"):
            low = [0, 0.58, -0.82, 0, 0.55, 0]
            high = [0.45, 1.0, -1.3, 0.3, 0.59, 0]
        elif "realman-rx" in rec["ids"][0]:
            low = [0, 0.91, 0.0, -1.18, 0, -0.15, 0, 0]
            high = [0.39, 0.47, 0.12, -0.78, 0, -0.12, 0.23, 0]
        elif "gen72" in rec["ids"][0]:
            low = [0, 0.2, 0.0, -1.25, 0, 0.2, 0]
            high = [0.49, 0.48, 0.12, -0.92, 0, 0.36, 0.23]
        elif n == 7:
            low = [-0.22, 0.17, 0, 1.28, 0, 0.86, 0]
            high = [0.56, 0.55, 0.03, 1.05, 0, 0.54, 0.3]
        else:
            low = [-0.25, 0.10, 0.94, 0, 0.81, 0]
            high = [0.47, 0.35, 0.68, 0.05, 0.3, 0.36]
    for i, j in enumerate(turns):
        a, b = j["lo"], j["hi"]
        name = j["name"].lower()
        start, end = 0, 0
        if arm:
            if i < len(low):
                start, end = low[i], high[i]
        elif vendor == "robotiq6":
            start, end = 0.06, 0.52
        elif j["kind"] == "prismatic":
            h = b if abs(b) > abs(a) else a
            start, end = 0.85 * h, 0.16 * h
        elif vendor == "unitree" and "dex3" in rec["ids"][0]:
            if "thumb_0" in name:
                start, end = -0.10, -0.34
            elif "thumb_1" in name:
                start, end = -0.52, -0.82
            elif "thumb_2" in name:
                start, end = -0.52, -0.9
            else:
                start, end = 0.08, 0.73
            if "left" in rec["ids"][0]:
                start, end = -start, -end
        elif vendor == "sharpa":
            if "thumb_cmc_fe" in name:
                start, end = 0.88, 1.03
            elif "thumb_cmc_aa" in name:
                start = end = 0.22
            elif "thumb" in name:
                start, end = (
                    (0.38, 0.56) if ("mcp_fe" in name or "ip" in name) else (0.0, 0.0)
                )
            elif "aa" not in name and "cmc" not in name:
                start, end = 0.055, 0.79
        elif vendor == "rm" and rec["description"].endswith("776.urdf"):
            start, end = 0.0, 0.0
        elif any(
            q in name
            for q in ["_abd", "spread", "yaw_", "_aa", "mpr_joint", "opposition"]
        ):
            start, end = 0, 0.03
        else:
            travel = b if abs(b) >= abs(a) else a
            if abs(travel) > 2.6 or b <= a:
                travel = 0
            if "thumb" in name or "cmc" in name or "_t_" in name:
                start, end = travel * 0.18, travel * 0.43
            else:
                start, end = travel * 0.045, travel * 0.50
        j["moves"] = [float(np.clip(v, a, b)) for v in [start, end]]
    for j in joints:
        if "moves" not in j:
            j["moves"] = [0.0, 0.0]
    # Honour mimic constraints where the source declares them.
    for _ in range(3):
        byName = {j["name"]: j for j in joints}
        for j in joints:
            if j["mimic"]:
                name, k, bias = j["mimic"]
                if name in byName:
                    j["moves"] = [
                        float(np.clip(k * v + bias, j["lo"], j["hi"]))
                        for v in byName[name]["moves"]
                    ]
    for j in joints:
        if j["kind"] == "prismatic":
            j["moves"] = [q * 1000.0 for q in j["moves"]]
        j["moves"] = [round(v, 6) for v in j["moves"]]


def mat(j, t):
    q = I.copy()
    q[:3, :3] = Rotation.from_quat(j["q"]).as_matrix()
    q[:3, 3] = j["at"]
    a = (1 - t) * j["moves"][0] + t * j["moves"][1]
    if j["kind"] == "prismatic":
        q[:3, 3] += q[:3, :3] @ (np.asarray(j["axis"]) * a)
    else:
        q[:3, :3] = (
            q[:3, :3] @ Rotation.from_rotvec(np.asarray(j["axis"]) * a).as_matrix()
        )
    return q


def fk(rig, t):
    return_list = []
    for j in rig:
        q = mat(j, t)
        return_list.append(return_list[j["p"]] @ q if j["p"] != -1 else q)
    return return_list


def model_code(r):
    return r["vendor"] + "-" + Path(r["description"]).stem.lower().replace("_", "-")


def convert(task):
    folder, rec = task
    k = model_code(rec)
    arm = rec["ids"][0].startswith("arm")
    visual, joints = (
        rg140
        if rec["description"] == "robotiq6/66.xacro"
        else {"franka": franka, "ur": ur, "xarm6": xarm}.get(rec["vendor"], urdf)
    )(folder, rec)
    keyframes(rec, joints)
    # Topological traversal keeps poses independent of XML element order.
    kids = {j["child"] for j in joints}
    graph = []
    ids = {j["parent"]: -1 for j in joints if j["parent"] not in kids}
    for key, _, _ in visual:
        if key not in kids:
            ids[key] = -1
    while len(graph) < len(joints):
        before = len(graph)
        for j in joints:
            if j["parent"] in ids and j["child"] not in ids:
                ids[j["child"]] = len(graph)
                graph.append(
                    dict(
                        p=ids[j["parent"]],
                        **{
                            k: j[k]
                            for k in ["at", "q", "axis", "kind", "moves", "name"]
                        },
                    )
                )
        if before == len(graph):
            raise RuntimeError("Non-tree description " + k)
    parts = []
    for i, (key, file, q) in enumerate(visual):
        raw = read_mesh(folder, file)
        v = transform(raw.vertices * 1000.0, q)
        f = np.array(raw.faces, dtype="int32")
        if np.linalg.det(q[:3, :3]) < 0:
            f = f[:, ::-1].copy()
        size = np.max(np.ptp(v, axis=0))
        if size < 0.1:
            continue
        assert size < 1700, (file, size)
        isbase = ids[key] in (-1, 0)
        limit = (
            4700
            if arm
            else (4800 if isbase or size > 60 else (1280 if size > 26 else 620))
        )
        if len(f) > limit + 80:
            old = np.ptp(v, axis=0)
            qv, qf = fs.simplify(
                np.ascontiguousarray(v),
                np.ascontiguousarray(f),
                target_count=limit,
                agg=5.0,
            )
            if len(qf) > 0 and max(abs(np.ptp(qv, axis=0) - old)) < max(
                0.8, size * 0.022
            ):
                v, f = qv, qf
            elif len(qf) > 0 and len(f) > 30000:
                v, f = qv, qf
        palette = "ceramic" if arm else "deep"
        if arm and i in (0, len(visual) - 1):
            palette = "dark"
        if arm and i == len(visual) - 2:
            palette = "sea"
        if not arm and (i == 0 or "palm" in key):
            palette = "sea"
        if not arm and any(
            t in key.lower() for t in ["tip", "distal", "end", "finger3", "_3_link"]
        ):
            palette = "ceramic"
        parts.append(mesh(v, f, key, "body", palette, bone=ids[key]))
    assert parts
    parts[0]["rig"] = graph
    # Estimate display bounds across both illustrated poses. All device models
    # remain in the upstream frame, independently of the adapter preview.
    combined = []
    for frac in [0, 0.25, 0.5, 0.75, 1]:
        ms = fk(graph, frac)
        pts = np.vstack(
            [transform(p["v"], ms[p["bone"]] if p["bone"] >= 0 else I) for p in parts]
        )
        combined.append(pts)
    points = np.vstack(combined)
    lower, upper = points.min(0), points.max(0)
    extent = upper - lower
    assert 20 < max(extent) < 3000, (k, extent)
    mx = max(np.max(np.abs(x["v"])) for x in parts)
    sc = min(200, int(32750 / mx))
    assert sc >= 1
    value = asset("device-" + k, parts, sc)
    base = combined[0]
    center = base.mean(0)
    P = np.linalg.svd(np.cov(base.T))[0]
    longest = P[:, 0]
    facing = P[:, -1]
    if longest @ center < 0:
        longest = -longest
    if arm:
        up = np.array([0, 0, 1.0])
        V = ms[-1][:3, 3] if ms else center
        ang = np.arctan2(V[1], V[0])
        view = np.array([np.sin(ang + 0.35), -np.cos(ang + 0.35), 0.32])
    else:
        up = (
            longest
            if abs(longest @ center) > np.linalg.norm(center) * 0.28
            else center / (np.linalg.norm(center) + 0.0001)
        )
        view = facing + 0.25 * P[:, 1] + 0.18 * up
    if k in ["rm-574", "rm-610", "rm-592", "rm-628"]:
        view = np.array([0.44, 1 if k in ["rm-574", "rm-610"] else -1, 0.63])
    if k == "rm-756":
        up = -up
    if k == "unitree-528":
        view = np.array([0.55, -1, 0.3])
    if k == "robotiq6-66":
        up = np.array([0.0, 0.0, 1.0])
        view = np.array([1.0, 0.28, 0.34])
    if k == "robotiq6-70":
        up = np.array([0.0, 0.0, 1.0])
        view = np.array([0.28, -1.0, 0.34])
    if k in ["franka-30", "piper-10"]:
        up = np.array([0, 0, 1])
        view = np.array([-1, 0.33, 0.37])
    if k in ["unitree-276", "unitree-277"]:
        up = np.array([1, 0, 0])
        view = np.array([0.25, -0.95, 1.35])
    out = {
        key: rec[key]
        for key in ["ids", "label", "vendor", "source", "series", "hand"]
        if key in rec
    }
    out.update(
        id=k,
        asset=value,
        up=up.round(5).tolist(),
        view=view.round(5).tolist(),
        moving=any(a["moves"][0] != a["moves"][1] for a in graph),
        size=extent.round(1).tolist(),
    )
    print(
        k,
        len(parts),
        np.round(extent).astype(int).tolist(),
        sum(len(p["t"]) for p in parts),
        value[2],
        flush=True,
    )
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("keys", nargs="*")
    a = p.parse_args()
    cases = [r for r in META["bodies"] if not a.keys or model_code(r) in a.keys]
    assert len({model_code(r) for r in cases}) == len(cases)
    with ProcessPoolExecutor(a.jobs) as pool:
        results = list(pool.map(convert, [(a.folder, r) for r in cases]))
    target = SITE / "devices.json"
    if a.keys:
        prev = json.loads(target.read_text(encoding="utf8")) if target.exists() else []
        results += [v for v in prev if v["id"] not in a.keys]
    target.write_text(
        json.dumps(
            sorted(results, key=lambda v: v["id"]),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
