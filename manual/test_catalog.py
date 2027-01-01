"""Run with python -m unittest manual.test_catalog after building the selector."""

from pathlib import Path
from unittest import TestCase
import base64, csv, gzip, json

ROOT = Path(__file__).parent


class CatalogTests(TestCase):
    @classmethod
    def setUpClass(cls):
        html = (ROOT / "index.html").read_text(encoding="utf8")

        def data(key):
            return json.loads(html.split(f'id="{key}">', 1)[1].split("</script>", 1)[0])

        cls.archive = data("files")
        cls.preview = data("geometry")
        cls.catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))

    def test_one_row_per_model(self):
        with (ROOT / "models.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        expected = {name: p for p in self.catalog for name in p["models"]}
        self.assertCountEqual(expected.keys(), [row["model"] for row in rows])
        self.assertEqual(len(expected), sum(len(p["models"]) for p in self.catalog))
        for row in rows:
            p = expected[row["model"]]
            self.assertEqual(row["plate"], p["id"])
            self.assertEqual(row["side"], p["side"])
            self.assertEqual(row["cad_path"], "cad/" + p["file"] + ".step")
            self.assertEqual(row["print_path"], "print/" + p["file"] + ".stl")

    def test_evidence_covers_all_routes(self):
        with (ROOT / "models.csv").open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                if row["report"].startswith("https://"):
                    self.assertTrue(row["restriction"])
                    continue
                with (ROOT / row["report"]).open(encoding="utf8") as report:
                    self.assertIn(
                        row["plate"], {case["plate"] for case in csv.DictReader(report)}
                    )

    def test_every_plate_pair_in_report(self):
        arms = [p["id"] for p in self.catalog if p["side"] == "arm"]
        tools = [p["id"] for p in self.catalog if p["side"] == "tool"]
        with (ROOT / "pairs.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertCountEqual(
            [(a, t) for a in arms for t in tools], [(r["arm"], r["tool"]) for r in rows]
        )
        for row in rows:
            self.assertLess(float(row["nominal_plate_overlap_mm3"]), 1e-4)

    def test_viewer_matches_catalog(self):
        self.assertEqual(len(self.preview["profiles"]), len(self.catalog))
        for p, ui in zip(self.catalog, self.preview["profiles"], strict=True):
            self.assertEqual(p, {k: ui[k] for k in p})
            self.assertIn(p["id"], self.preview["parts"])

    def test_portable_downloads_are_original_files(self):
        stems = [p["file"] for p in self.catalog] + ["fit-arm", "fit-tool"]
        paths = [
            f"{folder}/{stem}.{suffix}"
            for stem in stems
            for folder, suffix in [("print", "stl"), ("cad", "step")]
        ]
        self.assertCountEqual(paths, self.archive.keys())
        for path, b64 in self.archive.items():
            data = gzip.decompress(base64.b64decode(b64, validate=True))
            self.assertEqual((ROOT / path).read_bytes(), data, path)
            if path.endswith(".step"):
                self.assertIn(
                    f"PRODUCT('{Path(path).stem}'".encode("ascii"), data, path
                )
