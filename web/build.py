"""Build the two online libraries from the distributed single-file selectors."""

import base64, csv, gzip, json, re, shutil
from pathlib import Path
from packing import *
from manual_notes import localized
import xml.etree.ElementTree as ET

C = ROOT / "adapters"
M = ROOT / "manual"


def text(p):
    return p.read_text(encoding="utf8")


def slug(name):
    return re.sub("[^a-z0-9]+", "-", name.lower()).strip("-")


def compact(val):
    return json.dumps(val, ensure_ascii=False, separators=(",", ":"))


def add_native(model):
    return model["id"].split("-", 1)[-1]


def load_c05():
    html = text(C / "index.html")
    note = json.loads(
        html.split('id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
    )
    previews = {
        key: raw
        for key, raw in re.findall(
            'id="b-([A-Za-z0-9]+)-preview.json">([^<]+)</script>', html
        )
    }
    assert len(previews) == len(note["families"]) + 3
    result = {}
    for key, raw in previews.items():
        part = json.loads(gzip.decompress(base64.b64decode(raw)))
        result[key] = asset("c05-" + key, part)
    for profile in note["families"].values():
        k = profile["key"]
        folder = "adapters/library/" + profile["side"] + "s/" + k + "/"
        profile["files"] = {
            "plate": "plate.step",
            "stl": "plate.stl",
            "module": "module.step",
            "drawing": "face.svg",
            "dxf": "face.dxf",
            "bom": "parts.csv",
        }
        profile["files"] = {t: folder + p for t, p in profile["files"].items()}
        if profile.get("driver"):
            profile["files"]["driver"] = "adapters/library/access/" + k + ".step"
    for m in note["models"]:
        m["slug"] = add_native(m)
        if m["slug"] == "ruiyan-ry-h9":
            m["routes"][0].update(
                note="The published H9 download inspected here contains a folder labelled RY-J3. An identified H9 mounting reference is still needed.",
                note_zh="本次获取的 H9 下载包内目录标为 RY-J3。等待明确的 H9 安装面资料。",
            )
        for v in m["routes"]:
            v["slug"] = v["mode"]
            if v.get("ring") == "Integral":
                v["slug"] = "nested"
            if v.get("ring") == "OEM breakaway":
                v["slug"] = "breakaway"
            v["evidence"] = [note["refs"][r]["source"] for r in v["refs"]]
    note.pop("refs")
    note.update(assets=result)
    return note


def manual_alias(name, side, auto):
    v = re.sub(r"\s*[·(].*", "", name)
    a = slug(v)
    if name.startswith("Sharpa Wave W01 R (wrist A)"):
        return "sharpa-wave-w01-right-wrist-a"
    if name == "Franka Panda (FER)":
        return "franka-panda-fer"
    # Explicit matches only. A broad family name cannot silently select one revision.
    explicit = {
        "agilex-piper-two-finger-gripper": "agilex-piper-stock-two-finger",
        "agibot-omnihand-pro-2025-l": "agibot-omnihand-pro-2025",
        "agibot-omnihand-pro-2025-r": "agibot-omnihand-pro-2025",
        "brainco-revo2-basic": "brainco-revo-2-basic",
        "brainco-revo2-touch": "brainco-revo-2-touch",
        "brainco-revo2-pro": "brainco-revo-2-advanced",
        "franka-fr3-v2": "franka-fr3-v2-visual-revision",
        "franka-fr3-v2-1": "franka-fr3-v2-1-visual-revision",
        "franka-research-3": "franka-research-3-fr3",
        "franka-production-3": "franka-production-3-fp3",
        "realman-gen62": "realman-gen62-b-c4",
        "realman-gen72": "realman-gen72-b",
        "unitree-dex3-1-r": "unitree-dex3-1-standalone-right",
        "unitree-dex5-1": "unitree-dex5-1-standalone",
        "sharpa-wave-w01-r": "sharpa-wave-w01-right-wrist-b",
        "ruiyan-ry-h6-s611": "ruiyan-ry-h6",
    }
    if name.startswith("Ruiyan RY-H1 (16)"):
        return "ruiyan-ry-h1-16" + ("-a2" if "A2" in name else "")
    if a.startswith("wuji-hand"):
        a = "wuji-" + re.sub("-[lr]$", "", a)
    if a in explicit:
        return explicit[a]
    if a in auto:
        return a
    if a.startswith("rokae-xmate-"):
        opts = [x for x in auto if x.startswith(a + "-")]
        if len(opts) == 1:
            return opts[0]
    return ""


# Explicit native reference mappings. Sharing a bolt circle by itself is
# insufficient. The C05 assets use the source frame checked by the direct
# registrations, before R66 clocking. Left and right are separate records.
DIRECT_REFS = {
    ("realman-rm75-b", "A01"): ["rm_263"],
    ("realman-gen62", "A02"): ["rm_131"],
    ("realman-eco62-b-41-wrist", "A02"): ["rm_3"],
    ("realman-gen72-62-wrist", "A09"): ["rm_150"],
    ("agilex-nero", "A04"): ["piper_28"],
    ("agilex-piper", "A03"): ["piper_49"],
    ("agilex-piper-h-check-tap", "A03"): ["piper_69"],
    ("agilex-piper-l-check-tap", "A03"): ["piper_89"],
    ("agilex-piper-x-check-tap", "A03"): ["piper_109"],
    ("wuji-hand-direct-adapter-mount", "T07"): ["wuji_55"],
    ("wuji-hand-2-1", "T08"): ["wuji_254"],
    ("wuji-hand-2-2", "T08"): ["wuji_437"],
    ("wuji-hand-2-3-l", "T08"): ["wuji_630"],
    ("wuji-hand-2-3-r", "T08"): ["wuji_630"],
    ("wuji-hand-2-1", "T26"): ["wuji_380", "wuji_379"],
    ("wuji-hand-2-2", "T26"): ["wuji_572", "wuji_571"],
    ("wuji-hand-2-3-r", "T27"): ["wuji_636"],
    ("wuji-hand-2-3-l", "T28"): ["wuji_632"],
}


def load_manual(c):
    html = text(M / "index.html")
    ds = json.loads(html.split('id="geometry">', 1)[1].split("</script>", 1)[0])
    catalog = {}
    models = {}
    equivalent = {m["slug"]: m for m in c["models"]}
    with (M / "models.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = {(r["model"], r["plate"]): r for r in csv.DictReader(f)}
    raw = {}
    for key, (vb, fb) in ds["parts"].items():
        v = np.frombuffer(base64.b64decode(vb), dtype="<i2").reshape(-1, 3) / 500.0
        f = np.frombuffer(base64.b64decode(fb), dtype="<u2").reshape(-1, 3)
        color = {"nut": "gold", "washer": "amber", "bolt": "graph"}.get(
            key, "arm" if key[0] == "A" else "ivory"
        )
        raw[key] = mesh(v, f, key, "master" if key[0] in "AT" else "hardware", color)
    assets = {}
    for k, part in raw.items():
        if part["g"] == "master":
            assets[k] = asset("s68-" + k, [part], 500)
    hardware = []
    for key in ("nut", "bolt", "washer"):
        layer = raw[key]
        for x, y in ds["ears"]:
            hardware.append(dict(layer, v=layer["v"] + [x, y, 0]))
    assets["bolts"] = asset("s68-bolts", hardware, 400)
    for s in ds["profiles"]:
        k = s["id"]
        side = s["side"]
        folder = "manual/"
        s["key"] = k
        s["summary"] = s["layout"]
        s["zhManual"] = localized(s)
        s["files"] = {
            "plate": folder + "cad/" + s["file"] + ".step",
            "stl": folder + "print/" + s["file"] + ".stl",
        }
        catalog[k] = s
        for name, basis in zip(s["models"], s["checks"]):
            row = rows[name, k]
            short = name.split(" · ")[0]
            modelID = s.get("url_slug") or slug(short)
            if modelID not in models:
                match = manual_alias(name, side, equivalent)
                brand = next(
                    (
                        m["brand"]
                        for m in c["models"]
                        if short.lower().startswith(m["brand"].lower() + " ")
                    ),
                    short.split()[0],
                )
                modelName = short[len(brand) :].strip()
                if brand == "Wuji":
                    brand = "WUJI"
                models[modelID] = dict(
                    id=side + "-" + modelID,
                    slug=modelID,
                    brand=brand,
                    model=modelName,
                    zh=equivalent.get(match, {}).get("zh", brand),
                    side=side,
                    source=s["sources"][0] if s["sources"] else "",
                    routes=[],
                    equivalent=match,
                )
            mode = {"Factory adapter": "keep", "Bare wrist": "direct"}.get(
                s.get("mount"), "native"
            )
            level = "GAUGE" if s.get("scope") or s["mode"] == "gauge" else "MANUAL"
            r = dict(
                family=k,
                level=level,
                mode=mode,
                slug=mode,
                note=s["note"],
                basis=basis,
                evidence=s["sources"][1:],
                report="manual/" + row["report"] if row["report"] else "",
                label=name,
            )
            if (modelID, k) in DIRECT_REFS:
                ids = DIRECT_REFS[modelID, k]
                r["mating"] = dict(key=ids[0], roll=0)
                if len(ids) > 1:
                    r["mating"]["left"] = ids[1]
            assert all(v["slug"] != mode for v in models[modelID]["routes"]), (name, k)
            models[modelID]["routes"].append(r)
    return dict(
        models=sorted(
            models.values(),
            key=lambda v: (v["side"], v["brand"].casefold(), v["model"]),
        ),
        assets=assets,
        families=catalog,
    )


def run():
    (SITE / "vendor").mkdir(exist_ok=True, parents=True)
    (SITE / ".nojekyll").touch()
    for name in ["three.min.js", "OrbitControls.js", "LICENSE"]:
        shutil.copyfile(
            C / "viewer" / name,
            SITE / "vendor" / ("three-license.txt" if name == "LICENSE" else name),
        )
    c = load_c05()
    m = load_manual(c)
    m["ears"] = json.loads(
        text(M / "index.html").split('id="geometry">', 1)[1].split("</script>", 1)[0]
    )["ears"]
    gauge = (
        text(M / "web" / "gauge.js")
        .replace("gaugeSVG(a,t)", "gaugeSVG(a,t,labels)")
        .replace("document.getElementById(p.side).value", "labels[p.side]")
    )
    (SITE / "manual-face.js").write_text(gauge, encoding="utf8", newline="\n")
    (SITE / "faces").mkdir(exist_ok=True)
    for k, v in c["families"].items():
        shutil.copyfile(ROOT / v["files"]["drawing"], SITE / "faces" / (k + ".svg"))
    print(
        "C05",
        len(c["models"]),
        len(c["assets"]),
        "Manual",
        len(m["models"]),
        len(m["assets"]),
    )
    for k, ds in [("c05", c), ("s68", m)]:
        for model in ds["models"]:
            if k == "s68":
                for route in model["routes"]:
                    if route["report"] and not (ROOT / route["report"]).is_file():
                        route["report"] = ""
        (SITE / (k + ".json")).write_text(
            compact(ds) + "\n", encoding="utf8", newline="\n"
        )
    print("CAD assets", sum(v[2] for p in [c, m] for v in p["assets"].values()))


if __name__ == "__main__":
    run()
