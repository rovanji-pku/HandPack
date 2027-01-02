"""Build an E66 or R66 selector and its self-contained cutaway.

Embed HandPack plates and bench geometry only. Body references and the
registered display layer remain on the website with the vendor notices.
"""

from pathlib import Path
import argparse, base64, gzip, io, json, re, zipfile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"


def read(path):
    return path.read_text(encoding="utf-8")


def b64(data):
    return base64.b64encode(data).decode("ascii")


def tagged(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )


def sample_zip(target, system):
    folder = target / "fit"
    buf = io.BytesIO()
    with zipfile.ZipFile(
        buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=7
    ) as z:
        for f in sorted(folder.iterdir()):
            if f.suffix not in [".stl", ".step", ".jpg", ".json", ".md", ".csv"]:
                continue
            info = zipfile.ZipInfo("HandPack-" + system.upper() + "-fit/" + f.name)
            contents = f.read_bytes()
            if f.name == "README.md":
                contents = (
                    read(f)
                    .replace(
                        "](../",
                        "](https://github.com/rovanji-pku/HandPack/blob/main/"
                        + target.name
                        + "/",
                    )
                    .encode("utf8")
                )
            z.writestr(
                info, contents, compress_type=zipfile.ZIP_DEFLATED, compresslevel=7
            )
    return buf.getvalue()


def page(html, archive, system, target):
    icon = "data:image/svg+xml;base64," + b64((SITE / "mark.svg").read_bytes())
    text = (
        read(SITE / html)
        .replace(
            'href="./"',
            'href="https://rovanji-pku.github.io/HandPack/?system=' + system + '"',
        )
        .replace("mark.svg", icon)
    )
    text = text.replace("/main/adapters/INDEX.md", "/main/" + target.name + "/INDEX.md")
    scripts = re.findall(r'<script defer src="([^"]+)"></script>', text)
    assert len(scripts) >= 5
    text = re.sub(r'<script defer src="[^"]+"></script>\s*', "", text)

    def inline(m):
        return "<style>\n" + read(SITE / m[1]) + "\n</style>"

    text = re.sub(r'<link rel="stylesheet" href="([^"]+)"\s*/>', inline, text)
    text = text.replace(
        "</head>",
        """<style>
        #filters label{display:none}
        .offTag{padding:4px 12px;color:#115a54;font-size:13px;font-weight:650;}
        @media (max-width:720px){.offTag{margin:auto}}
        </style></head>""",
    )
    notice = read(SITE / "vendor/three-license.txt").replace("--", "—")
    parts = [
        "<!--\n" + notice + "\n-->",
        '<script type="application/json" id="'
        + system
        + '-files">'
        + tagged(archive)
        + "</script>",
    ]
    for file in [Path(__file__).with_name("workshop.js"), *[SITE / k for k in scripts]]:
        js = read(file).replace("</script", r"<\/script")
        parts.append("<script>\n" + js + "\n</script>")
    text = text.replace("</body>", "\n".join(parts) + "\n</body>")
    assert not re.search(r"<script[^>]+src=", text)
    return text.encode("utf8")


def packets(data, keys):
    result = {}
    for k in keys:
        name, _, size = data["assets"][k]
        source = (SITE / "meshes" / name).read_bytes()
        assert len(source) == size
        result[name] = b64(source)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--system", choices=["e66", "r66"], default="r66")
    system = p.parse_args().system
    target = ROOT / ("axial" if system == "e66" else "direct")
    data = json.loads(read(SITE / (system + ".json")))
    sample = {
        k: data[k]
        for k in ("station", "slope", "axisZ", "pitch", "threadTravel", "system")
        if k in data
    }
    names = ("station", "section")
    sample["assets"] = {k: data["assets"][k] for k in names}
    cut = page(
        "joint.html",
        dict(
            catalog=sample,
            meshes=packets(data, names),
            sample=b64(sample_zip(target, system)),
        ),
        system,
        target,
    )
    (target / "fit" / "index.html").write_bytes(cut)
    files = {}
    thumbs = {}
    for k, f in data["families"].items():
        for item in f["files"].values():
            assert item.startswith((target.name + "/cad/", target.name + "/print/"))
            files[item] = b64(
                gzip.compress((ROOT / item).read_bytes(), compresslevel=7, mtime=0)
            )
        thumbs[system + "-" + k] = b64(
            (SITE / "thumbs" / (system + "-" + k + ".webp")).read_bytes()
        )
    assert len(files) == 2 * len(data["families"])
    index = page(
        "index.html",
        dict(
            catalog=data,
            meshes=packets(data, [k for k in data["assets"] if k not in names]),
            files=files,
            thumbs=thumbs,
            cutaway=b64(cut),
        ),
        system,
        target,
    )
    (target / "index.html").write_bytes(index)
    print(
        system.upper() + " workshop",
        len(files),
        "plate files,",
        len(index),
        "bytes. Cutaway",
        len(cut),
        "bytes.",
    )


if __name__ == "__main__":
    main()
