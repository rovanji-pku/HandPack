"""Audit exported E66 records without reading manufacturer files."""

from collections import Counter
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
            self.assertLess(checked[k]["max_driver_mm3"], 1e-4)
            self.assertGreaterEqual(
                checked[k]["projected_seat_area_mm2"], 15.0 if k[0] == "A" else 14.1
            )
            self.assertAlmostEqual(p["outside_mm"], max(74.30, p["base_od_mm"]))
            self.assertAlmostEqual(
                p["ear_rise_mm"], (p["outside_mm"] - p["base_od_mm"]) / 2
            )
        self.assertEqual(sum(p["base_od_mm"] == 66 for p in self.parts.values()), 34)
        self.assertEqual(
            {
                k: p["outside_mm"]
                for k, p in self.parts.items()
                if p["outside_mm"] > 74.3
            },
            {"A07": 102, "A08": 79, "T09": 78},
        )
        models = read("models.csv")
        self.assertEqual(len(models), 88)
        self.assertEqual({r["plate"] for r in models}, set(self.parts))
        db = read("../docs/e66.json")
        self.assertEqual(db["axes"], [345, 75, 165, 255])
        for row in models:
            k = row["plate"]
            self.assertEqual(
                float(row["native_rotation_deg"]), self.parts[k]["clock_deg"]
            )
            self.assertEqual(row["order"], db["families"][k]["order"])
            self.assertIn("?system=e66&", row["view"])
            for key in ("step", "stl"):
                self.assertTrue((ROOT.parent / row[key]).is_file())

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

    def test_original_hardware(self):
        refs = read("references.csv")
        self.assertEqual(
            Counter(r["status"] for r in refs),
            {"clear": 76, "surface only": 4, "clearance only": 2},
        )
        for r in refs:
            self.assertEqual(float(r["clock_deg"]), self.parts[r["plate"]]["clock_deg"])
            if r["status"] == "surface only":
                self.assertFalse(
                    r["insertion_mm3"] or r["fastener_mm3"] or r["stop_mm3"]
                )
                continue
            for k in ("insertion_mm3", "fastener_mm3"):
                self.assertLess(float(r[k]), 1e-4)
            if r["status"] == "clear":
                self.assertGreater(float(r["stop_mm3"]), 0.02)
        rows = read("access.csv")
        self.assertEqual(len(rows), 53)
        for r in rows:
            if r["sequence"] == "device-first":
                for k in ("full_head_margin", "long_bit_margin"):
                    self.assertGreaterEqual(float(r[k]), 0.08)
            if r["sequence"] == "short-key":
                self.assertEqual(r["plate"], "T02")
                for k in ("prestaged_head_margin", "short_tip_margin"):
                    self.assertGreaterEqual(float(r[k]), 0.08)
                self.assertEqual(r["short_handle_triangle_hits"], "0")
            for k in ("extra_plate_hit_mm3", "extra_screw_hit_mm3"):
                if r[k]:
                    self.assertLess(float(r[k]), 1e-4)
        palm = next(r for r in rows if r["reference"] == "right_hand_palm_link.STL")
        self.assertLess(float(palm["long_bit_margin"]), 0)
        self.assertGreater(float(palm["prestaged_head_margin"]), 0.40)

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
                    4 * float(v["tension_per_screw_N"]),
                    delta=0.0025,
                )
                self.assertGreater(float(v["contact_area_mm2"]), 0)
            self.assertEqual(float(d["Z+"]["closure_N"]), 0)
            self.assertAlmostEqual(float(d["Z-"]["closure_N"]), 29.42, delta=0.001)

        worst = read("comparison.csv")
        self.assertEqual(len(worst), len(self.pairs))
        self.assertEqual({(r["arm"], r["tool"]) for r in worst}, self.pairs)
        for r in worst:
            self.assertAlmostEqual(
                math.hypot(*(float(r[k]) for k in ("gx", "gy", "gz"))), 1.0, delta=2e-6
            )
            self.assertLessEqual(
                float(r["E66_peak_axes_N"]), float(r["E66_any_direction_N"])
            )
            self.assertLess(float(r["refinement_delta_N"]), 0.062)

    def test_sample(self):
        c = read("fit/checks.json")
        self.assertGreater(c["wrong_pocket_mm3"], 0.1)
        self.assertGreater(c["overtravel_mm3"], 0.1)
        self.assertLess(c["axial_max_mm3"], 1.0e-4)
        self.assertEqual(len(c["offsets_mm3"]), 8)
        for q in c["offsets_mm3"]:
            self.assertLess(q["at_015"], 1.0e-4)
            self.assertGreater(q["at_025"], 0.01)
        self.assertAlmostEqual(c["short_pocket_stand_off_mm"], 0.70)
        self.assertAlmostEqual(c["pilot_tip_clearance_mm"], 0.25)
        self.assertAlmostEqual(sum(x["volume_cc"] for x in c["parts"][:2]), 5.067)
        for row in c["parts"]:
            for suffix in [".step", ".stl"]:
                self.assertTrue((ROOT / "fit" / (row["name"] + suffix)).is_file())
        v = read("driver.json")
        self.assertEqual(v["assembly_check"]["solids"], 11)
        self.assertFalse(v["assembly_check"]["overlap"])
        self.assertAlmostEqual(v["recess_mm"], 0.35)
        self.assertAlmostEqual(v["staged_tip_z_mm"], -2.70)
        self.assertAlmostEqual(v["turns"] * 0.50, c["thread_travel_mm"])
        self.assertAlmostEqual(c["thread_travel_mm"] - 2.4, 0.70)
        seq = read("fit/sequence.json")
        self.assertEqual((seq["frames"], seq["assembly_solids"]), (101, 4))
        self.assertFalse(seq["failed_frames"])
        self.assertEqual(seq["body_pair_observations"], 101 * 6)

    def test_alignment(self):
        rows = read("alignment.csv")
        self.assertEqual(len(rows), 120)
        self.assertEqual(
            Counter(r["result"] for r in rows), {"clear": 64, "blocked": 56}
        )
        for label in ("clear", "blocked"):
            group = [r for r in rows if r["result"] == label]
            self.assertEqual(
                {r[k] for r in group for k in ("arm", "tool")}, set(self.parts)
            )
            for r in group:
                ok = label == "clear"
                self.assertEqual(float(r["min_pilot_margin_mm"]) > 0, ok)
                self.assertEqual(float(r["overlap_mm3"]) < 0.0001, ok)
                if ok:
                    self.assertLess(float(r["seated_screw_interference_mm3"]), 0.0001)
                else:
                    self.assertFalse(r["seated_screw_interference_mm3"])

    def test_short_key(self):
        trial = read("key_motion.json")
        self.assertEqual(
            (trial["solids"], trial["ears"], trial["positions_per_ear"]), (11, 4, 101)
        )
        self.assertEqual(trial["access_envelope_checks"], 404)
        self.assertGreater(trial["exact_brep_pairs"], 1500)
        self.assertFalse(trial["failed_poses"])
        db = read("../docs/e66.json")
        self.assertAlmostEqual(
            trial["screw_advance_mm"], db["pitch"] * trial["screw_turn_deg"] / 360
        )
        self.assertAlmostEqual(
            trial["min_tip_clearance_during_return_mm"],
            db["driver"]["retract"] - db["driver"]["engagement"],
        )

    def test_film(self):
        result = read("motion.json")
        film = read("../docs/media/e66-motion.json")
        frames = film["samples"]
        self.assertEqual((film["fps"], len(frames)), (60, 456))
        self.assertEqual(result["frames"], len(frames))
        self.assertEqual((result["solids"], result["unique_poses"]), (10, 204))
        self.assertEqual(result["intersection_tests"], 2415)
        self.assertFalse(result["failed_frames"])
        self.assertEqual(frames[0], [0, 0, 0])
        self.assertEqual(frames[-1], frames[0])
        self.assertEqual(frames[228], [22000, 18400, 6200])
        for i, row in enumerate(frames):
            self.assertEqual(row, frames[-i])
            lift, gap, turns = [v / film["scale"] for v in row]
            self.assertAlmostEqual(min(lift, 3.10), turns * 0.50, delta=0.0008)
            if gap:
                self.assertAlmostEqual(lift, 22.0)
        for file, signature in [
            ("assembly.gif", b"GIF8"),
            ("../docs/media/e66.mp4", b"ftyp"),
        ]:
            with (ROOT / file).open("rb") as stream:
                self.assertIn(signature, stream.read(16))

    def test_hardware_and_guards(self):
        rows = read("fasteners.csv")
        self.assertEqual({r["plate"] for r in rows}, set(self.parts))
        self.assertEqual(sum(int(r["axes"]) for r in rows), 190)
        self.assertEqual([r["plate"] for r in rows if r["axes"] == "0"], ["T16"])
        for r in rows:
            if r["plate"] == "T16":
                continue
            self.assertLess(float(r["native_to_plate_mm3"]), 0.0001)
            self.assertLess(float(r["native_to_common_mm3"]), 0.0001)
            self.assertGreater(float(r["minimum_hardware_gap_mm"]), 2.78)
        guards = {r["plate"]: r for r in read("guards.csv")}
        self.assertEqual(set(guards), {"A01", "A09", "T01", "T07"})
        for k, r in guards.items():
            self.assertEqual(int(r["outer_segments"]), 4)
            self.assertGreaterEqual(
                float(r["outer_sampled_deg"]), 75 if k == "T07" else 300
            )
            if k != "T07":
                self.assertEqual(
                    float(r["inner_verified_deg"]), 226 if k == "T01" else 360
                )

    def test_wrist_supports(self):
        rings = read("rings.json")
        self.assertEqual(len(rings["gaps_mm"]), 8)
        self.assertEqual(len(rings["results"]), 10)
        self.assertEqual(sum(r["count"] for r in rings["results"]), 486)
        for r in rings["results"]:
            self.assertEqual(r["count"], 3 * len(r["depths_mm"]) * len(r["angles_deg"]))
            self.assertGreater(r["min_fraction"], 0.98)
            self.assertGreater(r["stop_mm3"], 0.02)
            self.assertLess(max(r["approach_mm3"], r["bore_intersection_mm3"]), 1.0e-4)
        visits = read("wrists.json")
        self.assertEqual(
            Counter(r["trial"] for r in visits),
            {
                "pro": 2,
                "skirt": 1,
                "retained": 3,
                "bare": 3,
                "converter": 1,
                "socket": 3,
            },
        )
        self.assertEqual(sum(len(r["gaps_mm"]) for r in visits), 127)
        for r in visits:
            self.assertEqual(r["system"], "E66")
            self.assertEqual(r["clock_deg"], self.parts[r["plate"]]["clock_deg"])
            self.assertGreater(r.get("material_fraction_min", 1), 0.97)
            self.assertGreater(r.get("stop_mm3", r.get("overtravel_mm3")), 0.02)
            for name in (
                "worst_approach_mm3",
                "screw_path_mm3",
                "lead_intersection_mm3",
                "axial_worst_mm3",
                "lead_interference_mm3",
                "screw_interference_mm3",
                "lateral_small_worst_mm3",
                "approach_max_mm3",
                "tool_path_mm3",
                "insertion_max_mm3",
                "max_blocked_mm3",
                "max_mm3",
                "driver_mm3",
                "plate_exit_mm3",
                "approach_mm3",
            ):
                self.assertLess(r.get(name, 0) or 0, 1.0e-4)
            if r["trial"] == "retained":
                self.assertEqual(len(r["wrong_clock_mm3"]), 5)
                self.assertGreater(min(r["wrong_clock_mm3"]), 0.5)
            if r["trial"] == "bare":
                self.assertGreater(r["lateral_block_min_mm3"], 0.005)
            if r["trial"] == "pro":
                self.assertGreater(
                    min(r["lip_control_mm3"], r["shell_control_sum_mm3"]), 1
                )
        from xml.etree import ElementTree as ET

        content = ET.parse(ROOT / "sections.svg")
        labels = {t.text for t in content.iter("{http://www.w3.org/2000/svg}text")}
        self.assertEqual(
            labels & self.parts.keys(), {r["plate"] for r in visits + rings["results"]}
        )

    def test_local_compliance(self):
        rows = read("fit/local_response.csv")
        for k in ("E66_pilot", "E66_receiver"):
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
            content = html.split('id="e66-files">', 1)[1].split("</script>", 1)[0]
            return json.loads(content)

        docs = ROOT.parent / "docs"
        app = archive((ROOT / "index.html").read_text(encoding="utf8"))
        self.assertEqual(app["catalog"], read("../docs/e66.json"))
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
            self.assertTrue(path.startswith(("axial/cad/", "axial/print/")))
            self.assertEqual(
                gzip.decompress(base64.b64decode(packed, validate=True)),
                (ROOT.parent / path).read_bytes(),
            )
        for k in self.parts:
            thumb = base64.b64decode(app["thumbs"]["e66-" + k], validate=True)
            self.assertEqual(
                thumb, (docs / "thumbs" / ("e66-" + k + ".webp")).read_bytes()
            )
        cut = base64.b64decode(app["cutaway"], validate=True)
        self.assertEqual(cut, (ROOT / "fit/index.html").read_bytes())
        example = archive(cut.decode("utf8"))
        packets = {**app["meshes"], **example["meshes"]}
        self.assertEqual(
            set(packets), {a[0] for a in app["catalog"]["assets"].values()}
        )
        for name, raw in packets.items():
            self.assertTrue(name.startswith("e66-"))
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
                        z.read("HandPack-E66-fit/" + path.name), path.read_bytes()
                    )

    def test_links(self):
        for p in ROOT.rglob("*.md"):
            for url in re.findall(r"\]\(([^)\s]+)\)", p.read_text(encoding="utf8")):
                if url.startswith(("https:", "#")):
                    continue
                self.assertTrue((p.parent / url.split("#")[0]).exists(), (p.name, url))


if __name__ == "__main__":
    unittest.main()
