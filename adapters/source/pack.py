"""Build the single-file, offline C05 viewer from generated components and meshes."""

import base64, gzip, json, re
from pathlib import Path
from templates import ROOT, REG, summary, spec


def read(p):
    return p.read_text(encoding="utf8")


def data(p):
    return json.loads(read(p))


def build():
    cat = ROOT / "catalog"
    web = ROOT / "viewer"
    lib = ROOT / "library"
    ex = lib / "examples"
    models = data(cat / "models.json")
    files = []

    def put(key, p):
        enc = base64.b64encode(
            gzip.compress(p.read_bytes(), compresslevel=6, mtime=0)
        ).decode("ascii")
        files.append(
            f'<script type="application/octet-stream" id="b-{key}">{enc}</script>'
        )

    for k, s in REG.items():
        folder = lib / (s["side"] + "s") / k
        s.update(
            summary=summary(s), spec=spec(s), check=data(folder / "validation.json")
        )
        access = lib / "access" / (k + ".step")
        if access.exists():
            put(k + "-access.step", access)
            s["driver"] = True
        for f in [
            "preview.json",
            "plate.stl",
            "plate.step",
            "module.step",
            "face.dxf",
            "face.svg",
            "parts.csv",
        ]:
            put(k + "-" + f, folder / f)
    for k in ["core", "R50", "S63"]:
        put(k + "-preview.json", ex / (k + ".json"))
    for mark, f in [("S63", "S63_O12"), ("R50", "R50_shoulder")]:
        put(mark + "-part", lib / "options" / (f + ".step"))
    refs = {}
    for tab in ["registrations", "mesh_registrations"]:
        for c in data(cat / (tab + ".json")):
            refs[c["id"]] = {"file": c["file"], "source": c["source"]}
    dataset = dict(
        models=models, families=REG, refs=refs, colors=data(ex / "colors.json")
    )
    payload = json.dumps(dataset, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    html = read(web / "template.html")
    repl = {
        "DATA": payload,
        "CSS": read(web / "style.css"),
        "APP": read(web / "app.js"),
        "THREE": read(web / "three.min.js"),
        "CONTROLS": read(web / "OrbitControls.js"),
        "ASSETS": "\n".join(files),
        "LICENSE": read(web / "LICENSE").replace("--", "—"),
    }
    html = re.sub("@@([A-Z]+)@@", lambda m: repl[m[1]], html)
    target = ROOT / "index.html"
    target.write_text(html, encoding="utf8", newline="\n")
    print(len(models), "models", len(files), "objects", target.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
