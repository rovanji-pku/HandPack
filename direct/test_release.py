"""Audit exported R66 records without reading manufacturer files."""

from pathlib import Path
import base64, io, zipfile, gzip
import csv, json, itertools, math, unittest, re

ROOT = Path(__file__).parent


def read(k):
    if k.endswith(".csv"):
        with (ROOT / k).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return json.loads((ROOT / k).read_text(encoding="utf8"))


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {p["id"]: p for p in read("sizes.json")}
        cls.pairs = set(
            itertools.product(
                *[[k for k in cls.parts if k.startswith(sign)] for sign in "AT"]
            )
        )

    def test_exports(self):
        self.assertEqual(
            set(self.parts), {p["id"] for p in read("../manual/catalog.json")}
        )
        self.assertEqual(len(self.pairs), 279)
        checked = {p["id"]: p for p in read("checks.json")}
        self.assertEqual(set(checked), set(self.parts))
        for k, p in self.parts.items():
            self.assertFalse(checked[k]["errors"], k)
            self.assertLessEqual(2 * checked[k]["max_radius"], p["outside_mm"] + 0.01)
            self.assertTrue((ROOT / "cad" / (p["file"] + ".step")).is_file())
            self.assertTrue((ROOT / "print" / (p["file"] + ".stl")).is_file())
        self.assertEqual(sum(p["outside_mm"] == 66 for p in self.parts.values()), 34)
        for entry in read("models.csv"):
            self.assertIn(entry["family"], self.parts)
            for k in ("step", "stl"):
                self.assertTrue((ROOT.parent / entry[k]).is_file())

    def test_pairs_and_stops(self):
        p = read("pairs.csv")
        self.assertEqual({(r["arm"], r["tool"]) for r in p}, self.pairs)
        self.assertEqual(len(p), len(self.pairs))
        self.assertTrue(
            all(t["result"] == "clear" and float(t["overlap_mm3"]) < 1e-4 for t in p)
        )
        paths = read("paths.csv")
        self.assertEqual({r["family"] for r in paths}, set(self.parts))
        for r in paths:
            self.assertLess(float(r["worst_mm3"]), 1.0e-4)
            self.assertGreater(
                min(
                    float(r[n])
                    for n in (
                        "overtravel_mm3",
                        "wrong90_mm3",
                        "wrong180_mm3",
                        "wrong270_mm3",
                    )
                ),
                0.10,
            )
        for r in read("references.csv"):
            self.assertIn(r["result"], ("clear", "surface only", "clearance only"))
            if r["result"] != "surface only":
                self.assertLess(float(r["worst_approach_mm3"]), 1e-4)
                self.assertLess(float(r["driver_intrusion_mm3"]), 1e-4)
            if r["result"] == "clear":
                self.assertGreater(float(r["overtravel_mm3"]), 0.02)

    def test_joint_forces(self):
        rows = read("load_cases.csv")
        self.assertEqual(len(rows), 6 * len(self.pairs))
        self.assertEqual(set((r["arm"], r["tool"]) for r in rows), self.pairs)
        for pair in self.pairs:
            d = {r["gravity"]: r for r in rows if (r["arm"], r["tool"]) == pair}
            self.assertEqual(set(d), {"X+", "X-", "Y+", "Y-", "Z+", "Z-"})
            for k, v in d.items():
                f = float(v["force_N"])
                self.assertAlmostEqual(
                    f, (1 if k[1] == "+" else -1) * 3 * 9.80665, places=5
                )
                self.assertAlmostEqual(
                    float(v["Mx_Nm"]), 0.2 * f if k[0] == "Y" else 0, places=5
                )
                self.assertAlmostEqual(
                    float(v["My_Nm"]), -0.2 * f if k[0] == "X" else 0, places=5
                )
                self.assertAlmostEqual(
                    float(v["closure_N"]),
                    4 * float(v["tension_per_screw_N"]) * math.sin(math.radians(10)),
                    delta=0.001,
                )
                self.assertGreater(float(v["contact_area_mm2"]), 0)
            self.assertEqual(float(d["Z+"]["closure_N"]), 0)
            self.assertAlmostEqual(float(d["Z-"]["closure_N"]), 29.42, delta=0.001)

    def test_sample(self):
        c = read("fit/checks.json")
        self.assertEqual(c["seated_solids"], 4)
        self.assertGreater(c["wrong_pocket_mm3"], 0.1)
        self.assertGreater(c["negative_straight_feed_mm3"], 0.1)
        self.assertGreater(c["stop_mm3"], 0.1)
        for pas in ["axial_gap_mm_and_overlap_mm3", "withdrawal_mm_and_overlap_mm3"]:
            self.assertGreaterEqual(len(c[pas]), 10)
            self.assertLess(max(x[1] for x in c[pas]), 0.0001)
        for _, d, v in c["lateral_offset_mm_and_overlap_mm3"]:
            self.assertTrue(v < 0.0001 if abs(d) < 0.2 else v > 0.01)
        for row in c["parts"]:
            for suffix in [".step", ".stl"]:
                self.assertTrue((ROOT / "fit" / (row["name"] + suffix)).is_file())

    def test_local_compliance(self):
        rows = read("fit/local_response.csv")
        for k in ("R66_long_key", "R66_long_pocket"):
            values = [v for v in rows if v["sample"] == k]
            self.assertEqual(
                [float(r["h_mm"]) for r in values], [1.25, 0.90, 0.65, 0.50, 0.42]
            )
            for v in values:
                self.assertEqual(float(v["load_N"]), 100.0)
                self.assertLess(float(v["force_error_N"]), 0.001)
                self.assertLess(float(v["moment_error_Nmm"]), 0.005)
                self.assertGreater(float(v["work_conjugate_travel_um"]), 0.0)
            last = float(values[-1]["work_conjugate_travel_um"])
            prev = float(values[-2]["work_conjugate_travel_um"])
            self.assertLess(abs(last / prev - 1), 0.05)

    def test_portable_files(self):
        def archive(html):
            self.assertNotRegex(html, r"<script[^>]* src=")
            content = html.split('id="r66-files">', 1)[1].split("</script>", 1)[0]
            return json.loads(content)

        docs = ROOT.parent / "docs"
        app = archive((ROOT / "index.html").read_text(encoding="utf8"))
        self.assertEqual(app["catalog"], read("../docs/r66.json"))
        self.assertEqual(len(app["files"]), 2 * len(self.parts))
        self.assertEqual(
            set(app["files"]),
            {
                path
                for f in app["catalog"]["families"].values()
                for path in f["files"].values()
            },
        )
        for path, packed in app["files"].items():
            self.assertTrue(path.startswith(("direct/cad/", "direct/print/")))
            self.assertEqual(
                gzip.decompress(base64.b64decode(packed, validate=True)),
                (ROOT.parent / path).read_bytes(),
            )
        for k in self.parts:
            thumb = base64.b64decode(app["thumbs"]["r66-" + k], validate=True)
            self.assertEqual(
                thumb, (docs / "thumbs" / ("r66-" + k + ".webp")).read_bytes()
            )
        cut = base64.b64decode(app["cutaway"], validate=True)
        self.assertEqual(cut, (ROOT / "fit/index.html").read_bytes())
        example = archive(cut.decode("utf8"))
        packets = {**app["meshes"], **example["meshes"]}
        self.assertEqual(
            set(packets), {a[0] for a in app["catalog"]["assets"].values()}
        )
        for name, raw in packets.items():
            self.assertTrue(name.startswith("r66-"))
            self.assertEqual(
                base64.b64decode(raw, validate=True),
                (docs / "meshes" / name).read_bytes(),
            )
        with zipfile.ZipFile(
            io.BytesIO(base64.b64decode(example["sample"], validate=True))
        ) as z:
            self.assertIsNone(z.testzip())
            for path in (ROOT / "fit").iterdir():
                if path.suffix in (".stl", ".step", ".json", ".csv"):
                    self.assertEqual(
                        z.read("HandPack-R66-fit/" + path.name), path.read_bytes()
                    )

    def test_links(self):
        for p in ROOT.rglob("*.md"):
            for url in re.findall(r"\]\(([^)\s]+)\)", p.read_text(encoding="utf8")):
                if url.startswith(("https:", "#")):
                    continue
                self.assertTrue((p.parent / url.split("#")[0]).exists(), (p.name, url))


if __name__ == "__main__":
    unittest.main()
