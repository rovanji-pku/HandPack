"""Pack the E66 parts, evidence and 279 selector sheets without vendor geometry."""

import argparse
import csv
import json
from io import BytesIO
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "axial"
PREFIX = "HandPack-E66-CAD/"
PROJECT = "https://github.com/rovanji-pku/HandPack/"
RELEASE = PROJECT + "blob/main/"


def sheets():
    packets = json.loads(
        subprocess.check_output(["node", str(ROOT / "web/e66-sheets.cjs")])
    )
    with (FOLDER / "pairs.csv").open(encoding="utf8") as f:
        expected = {r["arm"] + "-" + r["tool"] for r in csv.DictReader(f)}
    assert set(packets) == expected and len(packets) == 279
    for pair, svg in packets.items():
        page = ET.fromstring(svg)
        assert page.get("width") == "210mm" and page.get("height") == "297mm"
        assert page.get("viewBox") == "0 0 210 297"
        assert (
            "100 mm" in svg
            and "E66" in svg
            and "NaN" not in svg
            and "undefined" not in svg
        )
        assert all(code in svg for code in pair.split("-"))
        centers = [
            x
            for x in page.iter("{http://www.w3.org/2000/svg}circle")
            if x.get("stroke") == "#b05c22" and x.get("r") == "1.75"
        ]
        assert len(centers) == 8
        for top, bottom in zip(centers[:4], centers[4:]):
            assert abs(float(top.get("cx")) + float(bottom.get("cx")) - 210) < 1e-4
            assert abs(float(top.get("cy")) - float(bottom.get("cy")) + 116) < 1e-4
        if pair.endswith("-T12"):
            assert "Round end 30°" in svg
        if pair.endswith("-T13"):
            assert "Round end 120°" in svg
        yield "sheets/" + pair + ".svg", svg.encode("utf8")


def members():
    intro = """# HandPack E66 · Direct mounting kit

1. Open [the model index](axial/INDEX.md) and match the revision and the factory part that stays on the wrist. Each mounting route points to a STEP and STL. A number in brackets on a comparison sheet counts additional devices using that plate.
2. Find the A4 comparison sheet by the two plate codes. For example, [A01-T02](sheets/A01-T02.svg) covers the RM75-B and Dex3-1 R pair. Print in millimetres at 100% and measure the 100 mm bar. Orange locates the joint fasteners. The single tick marks the long pilot. Use the sheets to compare centres. Machine features and recess depths belong to the STEP model.
3. Read [the assembly order](axial/README.md#assembly-order) before fitting a device. Keep E66 on both sides. The smaller [test pair](axial/fit/README.md) exercises one screw and the long register.
4. Check [wrist supports](axial/SEATS.md), [fastener access](axial/access.csv) and [the scope of the static study](axial/LOADS.md). Keep trial pieces supported and unpowered. The plate catalogue includes measurement gauges.

[3D selector](https://rovanji-pku.github.io/HandPack/?system=e66) · [Full sources and motion](https://github.com/rovanji-pku/HandPack/tree/main/axial)
"""
    yield "README.md", intro.encode("utf8")
    files = """INDEX.md
LOADS.md
README.md
SEATS.md
access.csv
alignment.csv
checks.json
comparison.csv
comparison.jpg
driver.json
examples/E66_A01_T02.step
examples/E66_A01_T02_exploded.step
examples/E66_A01_T02_key.step
examples/E66_A01_T03.step
examples/E66_A01_T24.step
examples/E66_A03_T31.step
examples/E66_A05_T22.step
examples/E66_A06_T23.step
examples/E66_A07_T09.step
examples/E66_A08_T28.step
face.jpg
faces.jpg
fasteners.csv
fit/E66_pilot.step
fit/E66_pilot.stl
fit/E66_receiver.step
fit/E66_receiver.stl
fit/E66_sample.step
fit/E66_short_control.step
fit/E66_short_control.stl
fit/README.md
fit/checks.json
fit/local_response.csv
fit/sample.jpg
fit/sequence.json
guards.csv
key_motion.json
load_cases.csv
models.csv
motion.json
pairs.csv
paths.csv
references.csv
rings.json
sections.svg
sizes.json
studio.jpg
wrists.json""".splitlines()
    for plate in json.loads((FOLDER / "sizes.json").read_text(encoding="utf8")):
        files.extend(
            ["cad/" + plate["file"] + ".step", "print/" + plate["file"] + ".stl"]
        )
    for name in sorted(files):
        file = FOLDER / name
        assert file.resolve().is_relative_to(FOLDER)
        content = file.read_bytes()
        if file.suffix == ".md":
            # Keep internal links local. Send omitted code and media to their public files.
            def resolve(m):
                url = m[1]
                if url.startswith(("https:", "#")):
                    return m[0]
                target = (file.parent / url.split("#")[0]).resolve()
                if target.is_relative_to(FOLDER) and target.suffix not in (
                    ".py",
                    ".gif",
                ):
                    return m[0]
                suffix = ("#" + url.split("#", 1)[1]) if "#" in url else ""
                part = target.relative_to(ROOT).as_posix()
                if target.suffix == ".gif":
                    return "](studio.jpg)"
                return (
                    "]("
                    + (PROJECT + "tree/main/" if target.is_dir() else RELEASE)
                    + part
                    + suffix
                    + ")"
                )

            source = file.read_text(encoding="utf8").replace(
                "Release, lift and reassemble four axial M3 screws",
                "Three E66 assemblies with the centre pair separated",
            )
            content = re.sub(r"\]\(([^\s)]+)\)", resolve, source).encode("utf8")
        yield file.relative_to(ROOT).as_posix(), content
    yield from sheets()


def pack():
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, data in members():
            z.writestr(
                ZipInfo(PREFIX + name),
                data,
                compress_type=ZIP_DEFLATED,
                compresslevel=7,
            )
    with ZipFile(stream) as z:
        assert z.testzip() is None
        names = set(z.namelist())
        assert len(names) == len(z.namelist())
        for directory, ext, count in [
            ("axial/cad/", ".step", 40),
            ("axial/print/", ".stl", 40),
            ("axial/examples/", ".step", 10),
            ("sheets/", ".svg", 279),
        ]:
            assert (
                sum(n.startswith(PREFIX + directory) and n.endswith(ext) for n in names)
                == count
            )
        for name in names:
            rel = name[len(PREFIX) :]
            if name.endswith((".step", ".stl")):
                assert z.read(name) == (ROOT / rel).read_bytes()
            if name.endswith(".md"):
                for link in re.findall(r"\]\(([^)\s]+)\)", z.read(name).decode("utf8")):
                    if link.startswith(("https:", "#")):
                        continue
                    path = (ROOT / rel).parent / link.split("#")[0]
                    match = PREFIX + path.resolve().relative_to(ROOT).as_posix()
                    assert match in names or any(
                        n.startswith(match + "/") for n in names
                    ), (name, link)
    return stream.getvalue()


def main():
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/HandPack-E66-CAD.zip")
    path = parser.parse_args().out
    path.parent.mkdir(parents=True, exist_ok=True)
    data = pack()
    path.write_bytes(data)
    print(path.name, len(data), "bytes, 80 plate files, 10 examples and 279 sheets")


if __name__ == "__main__":
    main()
