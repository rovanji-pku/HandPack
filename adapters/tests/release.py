"""Offline release audit. Run from a clean checkout without OEM files."""

from pathlib import Path
import sys, csv, json, itertools, math, re, base64, gzip, xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import trimesh
import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source"))
from templates import REG, axes, entities
from library import readstep, solids, check, volume, BRepCheck_Analyzer


def read(p):
    return p.read_text(encoding="utf8")


def data(p):
    return json.loads(read(p))


def rows(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def folder(k):
    return ROOT / "library" / (REG[k]["side"] + "s") / k


def cad(p):
    q = readstep(p)
    n = solids(q)
    assert n and BRepCheck_Analyzer(q).IsValid(), p
    if p.name in ("plate.step", "module.step"):
        k = p.parent.name
        t = data(p.parent / "validation.json")
        assert t["key"] == k and not t["overlap"] and t["step_ok"]
        if p.name == "module.step":
            assert n == t["solids"] == len(rows(p.parent / "parts.csv")), p
    if p.with_suffix(".stl").exists():
        check(q, p.name)
        mesh = trimesh.load(p.with_suffix(".stl"), force="mesh", process=True)
        assert (
            n == 1
            and mesh.is_volume
            and mesh.is_watertight
            and mesh.is_winding_consistent
        ), p
        assert math.isclose(mesh.volume, volume(q), rel_tol=0.004), p
        if p.name == "plate.step":
            assert abs(volume(q) * 0.00281 - t["plate_g_7075"]) < 0.003, p
    return n


def documentation():
    for md in [
        *ROOT.glob("*.md"),
        ROOT.parent / "README.md",
        ROOT.parent / "docs/progress.md",
        ROOT.parent / "docs/validation.md",
    ]:
        if not md.exists():
            continue
        for path in re.findall(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"', read(md)):
            url = "".join(path)
            if url.startswith(("http:", "https:", "#", "mailto:")):
                continue
            target, _, fragment = url.partition("#")
            dest = md.parent / target
            if (
                not dest.exists()
                and ROOT not in dest.resolve().parents
                and not (ROOT.parent / "hardware").exists()
            ):
                continue
            assert dest.exists(), (md, url)
            if dest.name == "FAMILIES.md" and fragment:
                assert fragment.lower() in {k.lower() for k in REG}, url


def records():
    cat = ROOT / "catalog"
    res = ROOT / "results"
    models = data(cat / "models.json")
    flat = rows(ROOT / "models.csv")
    assert len(flat) == sum(len(v["routes"]) for v in models)
    assert len({m["id"] for m in models}) == len(models)
    reg = {}
    for kind, name in [
        ("registrations", "native_geometry"),
        ("mesh_registrations", "mesh_geometry"),
    ]:
        inp = data(cat / (kind + ".json"))
        rep = rows(res / (name + ".csv"))
        assert len(inp) == len(rep)
        for rule, test in zip(inp, rep):
            assert rule["id"] == test["id"] and rule["id"] not in reg
            assert rule["plate"] == test["plate"] and test["reference"] == rule["file"]
            assert (
                test["result"] == "clear"
                and float(test["overlap_mm3"]) < 0.0001
                and float(test["overtravel_mm3"]) > 0.02
            )
            assert float(test["blocked_mm3"]) < 0.0001
            assert re.fullmatch("[a-f0-9]{64}", rule["sha256"])
            if rule["plate"] != "T49G":
                assert float(test["minimum_witness_mm3"]) > 0.005
            reg[rule["id"]] = rule["plate"]
    used = set()
    for m in models:
        for r in m["routes"]:
            k = r["family"]
            if not k:
                assert r["level"] == "HOLD" and not r["refs"]
                continue
            assert m["side"] == REG[k]["side"]
            assert (REG[k]["style"] in ("gauge", "housing")) == (
                r["level"] == "GAUGE"
            ), (k, r["level"])
            if r["level"] in ("STEP", "MESH"):
                assert r["refs"]
            for ref in r["refs"]:
                assert reg[ref] == k
                used.add(ref)
    assert used == set(reg)
    assert set(REG) == {r["family"] for r in flat if r["family"]}
    assert [data(folder(k) / "validation.json") for k in REG] == data(
        res / "library.json"
    )
    assert {
        s["part"] for s in data(res / "station_checks.json") if not s["overlap"]
    } == set(REG)
    pairs = rows(res / "pairings.csv")
    combos = set(
        itertools.product(*[[k for k in REG if k[0] == side] for side in "AT"])
    )
    assert {(r["arm"], r["tool"]) for r in pairs} == combos and len(pairs) == len(
        combos
    )
    for r in pairs:
        a, b = (
            data(folder(r[k]) / "validation.json")["assembly_face_z_mm"]
            for k in ("arm", "tool")
        )
        assert math.isclose(float(r["face_span_mm"]), a - b, abs_tol=1e-4)
        assert float(r["module_gap_bound_mm"]) > 0
    path = rows(res / "exchange_path.csv")
    assert {r["family"] for r in path} == set(REG) | {"R50", "S63"}
    assert all(
        not r["interference"] and float(r["worst_overlap_mm3"]) < 0.00005 for r in path
    )
    screening = {v["id"]: v["route"] for v in data(res / "wrist_clearance.json")}
    assert "review" not in screening.values()
    assert {k for k, w in screening.items() if w == "R50"} == {
        x
        for m in models
        for r in m["routes"]
        if r.get("option") == "R50"
        for x in r["refs"]
    }
    for t in rows(res / "access.csv"):
        assert float(t["entry_mm"]) > 0 and float(t["interference_mm3"]) < 1e-4
        assert (ROOT / "library/access" / (t["plate"] + ".step")).exists()
    pro = data(res / "pro_wrist.json")
    assert len(pro["gaps_mm"]) == 7 and len(pro["results"]) == 6
    assert {(r["hand"], r["system"]) for r in pro["results"]} == set(
        itertools.product(("Pro_Right", "Pro_Left"), ("C05", "R66", "S68"))
    )
    for row in pro["results"]:
        assert len(row["solid_indices"]) == 6
        assert row["overtravel_mm3"] > 0.05 and row["head_stop_min_mm3"] > 0.1
        assert max(row["approach_max_mm3"], row["tool_path_mm3"]) < 1e-4
        assert min(row["lip_control_mm3"], row["shell_control_sum_mm3"]) > 1
    bare = data(res / "palm_guides.json")
    assert len(bare["gaps_mm"]) == 10 and len(bare["results"]) == 9
    assert bare["lateral_test_mm"] == [0.08, 0.95]
    assert {(r["reference"], r["system"]) for r in bare["results"]} == set(
        itertools.product(
            ["full_ry-h2-a1", "full_ry-h2-w0611", "full_ry-h6"], ["C05", "R66", "S68"]
        )
    )
    for r in bare["results"]:
        assert (
            r["axes"] == 6 and r["stop_mm3"] > 0.1 and r["material_fraction_min"] > 0.98
        )
        assert (
            r["lateral_block_min_mm3"] > 0.005 and r["lateral_small_worst_mm3"] < 1e-4
        )
        assert (
            max(
                r[q]
                for q in [
                    "axial_worst_mm3",
                    "lead_interference_mm3",
                    "screw_interference_mm3",
                ]
            )
            < 1e-4
        )
        if r["reference"] == "full_ry-h2-w0611":
            assert r["adjacent_solid_mm3"] < 1e-4
    skirt = data(res / "o12_skirt.json")
    assert len(skirt["gaps_mm"]) == 10
    assert {(r["system"], r["plate"]) for r in skirt["results"]} == {
        ("C05", "T50O"),
        ("R66", "T09"),
        ("S68", "T09"),
    }
    for r in skirt["results"]:
        assert max(r["insertion_max_mm3"], r["max_blocked_mm3"]) < 1e-4
        assert min(r["overtravel_mm3"], r["positive_seat_mm3"]) > 0.05
        assert r["material_fraction_min"] > 0.98 and r["axial_paths"] == 4
        assert r["rear_access"] == (8 if r["system"] == "C05" else 0)
        assert r["screw_end_to_joint_mm"] >= 2.5
    sockets = rows(res / "socket_checks.csv")
    expected = {("C05", k) for k in ["T40A", "T40B", "T40G", "A40G"]}
    expected.update(itertools.product(("R66", "S68"), ("T29", "T30", "T31")))
    assert len(sockets) == len(expected)
    assert {(r["system"], r["plate"]) for r in sockets} == expected
    for r in sockets:
        assert int(r["positions"]) == 12 and r["status"] == "clear"
        assert (
            int(r["side_axes"])
            == {"wrist_A": 5, "wrist_B": 6, "piper-retain": 4, "gripper_base": 4}[
                r["model"]
            ]
        )
        assert (
            max(float(r[k] or "0") for k in ["max_mm3", "driver_mm3", "plate_exit_mm3"])
            < 1e-4
        )
        assert float(r["stop_mm3"]) > 0.02 and float(r["screw_witness_mm3"]) > 0.002
        assert int(r["supports"]) >= 8 and float(r["material_fraction_min"]) > 0.97
    retained = data(res / "retained_rings.json")
    assert retained["wrong_clock_deg"] == [60, 120, 180, 240, 300]
    assert len(retained["gaps_mm"]) == 9 and len(retained["results"]) == 9
    for r in retained["results"]:
        assert r["axes"] == 6 and r["stop_mm3"] > 0.02 and r["screw_seat_mm3"] > 0.04
        assert (
            max(
                r[n]
                for n in (
                    "lead_intersection_mm3",
                    "screw_path_mm3",
                    "worst_approach_mm3",
                )
            )
            < 1e-4
        )
        assert r["material_fraction_min"] > 0.985
        assert len(r["wrong_clock_mm3"]) == 5 and min(r["wrong_clock_mm3"]) > 0.5
    assert {(r["reference"], r["system"]) for r in retained["results"]} == set(
        itertools.product(
            ("full_ry-h2-a1-ring", "full_ry-h2-w0611-ring", "full_ry-h6-ring"),
            ("C05", "R66", "S68"),
        )
    )
    piper = data(res / "piper_support.json")
    assert len(piper["gaps_mm"]) == 10
    pts = {p["system_plate"]: p for p in piper["results"]}
    assert set(pts) == {"C05/T27", "C05/T40G", "S68/T01", "R66/T01"}
    for line in pts.values():
        assert line["approach_mm3"] < 1e-4 and line["overtravel_mm3"] > 0.02
        assert (
            line["material_fraction_min"] > 0.97
            and len(line["witness_angles_deg"]) == 10
        )
    fasteners = pts["C05/T27"]["stock_vs_installed_fasteners_mm3"]
    assert len(fasteners) == 7 and max(fasteners.values()) < 1e-4
    assert pts["C05/T40G"]["tip_to_core_radial_mm"] >= 1
    arr = rows(res / "static_demand.csv")
    for a, b in zip(arr[::2], arr[1::2]):
        assert a["gravity"][0] == b["gravity"][0]
        for k in ("Fx_N", "Fy_N", "Fz_N", "Mx_Nm", "My_Nm", "Mz_Nm"):
            assert abs(float(a[k]) + float(b[k])) < 1e-6
    assert all(not r["overlap"] for r in data(res / "examples.json"))
    print(
        len(models),
        "entries",
        len(reg),
        "registered cases",
        len(pairs),
        "pair rows",
        len(path),
        "path samples",
        len(arr),
        "static demand rows",
        flush=True,
    )


def embedded():
    html = read(ROOT / "index.html")
    j = json.loads(
        html.split('id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
    )
    assert j["models"] == data(ROOT / "catalog/models.json")
    assert set(j["families"]) == set(REG)
    blobs = dict(
        re.findall(
            r'<script type="application/octet-stream" id="b-([^"]+)">([^<]+)</script>',
            html,
        )
    )

    def extract(i):
        return gzip.decompress(base64.b64decode(blobs.pop(i), validate=True))

    for k, s in REG.items():
        root = folder(k)
        assert j["families"][k]["check"] == data(root / "validation.json")
        assert all(j["families"][k][key] == v for key, v in s.items())
        for p in (
            "plate.step",
            "plate.stl",
            "module.step",
            "parts.csv",
            "face.svg",
            "face.dxf",
        ):
            assert extract(k + "-" + p) == (root / p).read_bytes(), (k, p)
        assert json.loads(extract(k + "-preview.json"))[0]["n"] == k
        if j["families"][k].get("driver"):
            assert (
                extract(k + "-access.step")
                == (ROOT / "library/access" / (k + ".step")).read_bytes()
            )
        svg = ET.parse(root / "face.svg").getroot()
        assert svg.get("width") == "210mm" and svg.get("height") == "297mm"
        assert "100 mm" in read(root / "face.svg")
        sheet = read(root / "face.dxf").splitlines()
        assert sheet[-1] == "EOF" and sheet.count("CIRCLE") == sum(
            e[1] == "CIRCLE" for e in entities(s)
        )
    for k, p in [("S63", "S63_O12"), ("R50", "R50_shoulder")]:
        assert (
            extract(k + "-part")
            == (ROOT / "library/options" / (p + ".step")).read_bytes()
        )
    for k in ("R50", "S63", "core"):
        assert len(json.loads(extract(k + "-preview.json")))
    assert not blobs, blobs.keys()
    with fitz.open(ROOT / "faces.pdf") as doc:
        assert len(doc) == len(REG) == len(doc.get_toc())
        for k, p in zip(REG, doc):
            assert k in p.get_text()
            assert any(
                abs(c["rect"].width * 25.4 / 72 - 100) < 0.02
                and abs(c["rect"].y0 * 25.4 / 72 - 275) < 0.05
                for c in p.get_drawings()
            )
    print("Offline archive, links and gauge scales OK", flush=True)


if __name__ == "__main__":
    records()
    documentation()
    embedded()
    files = sorted((ROOT / "library").rglob("*.step"))
    with ProcessPoolExecutor(3) as pool:
        n = sum(pool.map(cad, files))
    print(
        len(files),
        "valid STEP files with",
        n,
        "solids and",
        len(list((ROOT / "library").rglob("*.stl"))),
        "closed volume meshes",
    )
