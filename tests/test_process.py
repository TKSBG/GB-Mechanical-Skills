"""Regression and counterexample tests for the independently authored plan."""

import csv
import json
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gbmech.process import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "spindle"


class ProcessTests(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.path = self.root / "plan.json"
        self.out = self.root / "审查结果"
        self.plan = json.loads((EXAMPLE / "plan.json").read_text(encoding="utf8"))
        for filename, _ in self.plan["sources"].values():
            shutil.copyfile(EXAMPLE / filename, self.root / filename)

    def build(self):
        self.path.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf8")
        return generate(self.path, self.out)

    def reject(self):
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(self.out.exists())

    def test_bundle(self):
        result = self.build()
        stored = json.loads((self.out / "process-review.json").read_text(encoding="utf8"))
        self.assertEqual(stored, result)
        self.assertFalse(result["release"])
        self.assertFalse(result["issues"])
        self.assertEqual(len(result["holds"]), 5)
        self.assertEqual(len(result["owners"]), 20)
        self.assertEqual(result["owners"]["C05"], "OP40")
        self.assertEqual(len(result["inspection"]), 30)
        self.assertEqual(set(result["files"]), {x.name for x in self.out.iterdir()})
        with (self.out / "inspection.csv").open(encoding="utf-8-sig", newline="") as f:
            entries = list(csv.DictReader(f))
        self.assertEqual(30, len(entries))
        self.assertEqual(30, len({r["编号"] for r in entries}))
        self.assertTrue(all(not any(r[k] for k in ("实测值", "判定", "复核")) for r in entries))
        html = (self.out / "process.html").read_text(encoding="utf8")
        self.assertEqual(html.count("<article id="), 11)
        self.assertIn((self.out / "stages.svg").read_text(encoding="utf8"), html)

    def test_no_groove_before_cut(self):
        self.build()
        svg = ET.parse(self.out / "stages.svg")

        def polygons(state):
            return [p.get("points") for p in svg.findall(f".//{{*}}g[@id='{state}']//{{*}}polygon")]

        # The incoming OP40 profile is exactly the outgoing OP30 profile.
        self.assertEqual(polygons("turn")[-2:], polygons("groove")[:2])
        self.assertEqual(polygons("groove")[-2:], polygons("inspect")[:2])
        self.assertGreater(len(polygons("groove")[-1].split()), len(polygons("turn")[-1].split()))

    def test_signed_coordinates_and_shared_terms(self):
        rows = self.build()["coordinates"]
        self.assertEqual((rows[3]["width"], rows[3]["lo"], rows[3]["hi"]), ("54", "53.7", "54.3"))
        self.assertEqual((rows[4]["zr0"], rows[4]["zr1"]), ("-42", "-35"))
        self.assertEqual((rows[4]["lo"], rows[4]["hi"]), ("6.95", "7.05"))
        self.assertEqual(rows[4]["chain"], "C06")
        self.assertEqual(rows[4]["right_end"], ["-35.05", "-34.95"])
        self.assertEqual(rows[-1]["right_end"], ["0", "0"])

    def test_loss_is_radial_and_shortfall_survives(self):
        self.plan["allowances"][1]["interval"] = [48.4, 48.8]
        result = self.build()
        hole, journal, _ = result["allowances"]
        self.assertEqual((hole["lo"], hole["hi"]), ("0.16", "0.3"))
        self.assertEqual((journal["lo"], journal["margin"]), ("0.15", "-0.05"))
        self.assertEqual(len(result["issues"]), 1)
        self.assertIn("D01", result["issues"][0])

    def test_one_face_uses_full_difference(self):
        stock = self.plan["allowances"][1]
        stock.update(target="C01", interval=[206.7, 207], direction="decrease")
        self.assertEqual(self.build()["allowances"][1]["lo"], "0.55")

    def test_no_overwrite(self):
        self.out.mkdir()
        sentinel = self.out / "inspection.csv"
        sentinel.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            self.build()
        self.assertEqual(list(self.out.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b"keep")

    def test_failed_source_evidence(self):
        (self.root / "spindle.step").write_bytes(b"other part")
        self.reject()

    def test_wrong_revision_or_release(self):
        self.plan["release"] = True
        self.reject()
        self.plan["release"] = False
        self.plan["revision"] = "C"
        self.reject()

    def test_missing_source_and_traversal(self):
        self.plan["sources"]["drawing"][0] = "../after.pdf"
        self.reject()
        del self.plan["sources"]["drawing"]
        self.reject()

    def test_missing_surface_breakdown(self):
        self.plan["instances"].clear()
        self.reject()

    def test_missing_or_duplicate_characteristic(self):
        self.plan["operations"][-1]["recheck"].remove("C05")
        self.reject()
        self.plan["operations"][-1]["recheck"].extend(["C05", "C05"])
        self.reject()

    def test_unknown_setup_or_missing_reference(self):
        self.plan["operations"][1]["uses"].append("A")
        self.reject()
        self.plan["operations"][1]["uses"].clear()
        self.plan["operations"][3]["uses"].clear()
        self.reject()

    def test_wrong_station_and_stage(self):
        self.plan["axis"]["stations"][5][-1] = 35
        self.reject()
        self.plan["axis"]["stations"][5][-1] = -35
        self.plan["stages"]["sequence"][2][1] = "turn"
        self.reject()

    def test_missing_owner_or_recheck_too_soon(self):
        self.plan["operations"][4]["creates"].remove("C06")
        self.reject()
        self.plan["operations"][4]["creates"].append("C06")
        self.plan["operations"][3]["recheck"].append("C06")
        self.reject()

    def test_missing_evidence_of_allowance(self):
        self.plan["allowances"][0]["basis"] = ""
        self.reject()

    def test_csv_formula_and_html_text(self):
        self.plan["operations"][0]["name"] = "=1+1"
        self.plan["operations"][0]["why"] = "<script>alert(1)</script>"
        self.build()
        html = (self.out / "process.html").read_text(encoding="utf8")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("'=1+1", (self.out / "operations.csv").read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
