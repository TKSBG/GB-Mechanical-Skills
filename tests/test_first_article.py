"""One-piece inspections. All measurements below are synthetic."""
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from gbmech import first_article as fa
from gbmech.process import generate


PLAN = Path(__file__).resolve().parents[1] / "examples/spindle/plan.json"


class FirstArticleTests(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.root = Path(home.name)
        self.report = self.root / "process-review.json"
        self.form = self.root / fa.TEMPLATE
        self.received = self.root / "returned.csv"
        self.out = self.root / "review"
        generate(PLAN, self.root)
        self.template = fa.prepare(self.report, self.root)
        with self.form.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            self.fields = reader.fieldnames
            self.data = list(reader)
        self.index = {r["编号"]: r for r in self.data}

    def fill(self, mark, value, expanded="0.002"):
        row = self.index[mark]
        row.update(dict(zip(fa.FIELDS, [
            "TEST-1", "模拟", value, expanded, "TEST-U k=2", "20.0", "TEST-G",
            "TEST-CAL", "TEST-SECTION", "TEST-LOG", "TEST-INSPECTOR", "2026-12-23"
        ])))
        return row

    def evaluate(self):
        with self.received.open("w", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.fields)
            writer.writeheader()
            writer.writerows(self.data)
        return fa.check(self.report, self.received, self.out)

    def reject(self):
        with self.assertRaises(ValueError):
            self.evaluate()
        self.assertFalse((self.out / fa.RESULT).exists())

    def test_blank_is_pending_and_preserved(self):
        self.assertEqual(self.template["rows"], 30)
        self.assertFalse(self.template["release"])
        self.assertEqual(self.index["C14.11"]["单位"], "μm")
        self.assertEqual(self.index["C09"]["基准"], "A")
        self.assertTrue(all(not r[k] for r in self.data for k in fa.FIELDS))
        initial = self.form.read_bytes()
        result = fa.check(self.report, self.form, self.out)
        self.assertFalse(result["release"])
        self.assertEqual(result["counts"]["pending"], 30)
        self.assertEqual(result["csv_sha256"], hashlib.sha256(initial).hexdigest())
        self.assertEqual(result, json.loads((self.out / fa.RESULT).read_text(encoding="utf8")))
        self.assertGreater(len(result["process_holds"]), 0)
        with self.assertRaises(FileExistsError):
            fa.prepare(self.report, self.root)
        with self.assertRaises(FileExistsError):
            fa.check(self.report, self.form, self.out)
        self.assertEqual(initial, self.form.read_bytes())

    def test_boundaries_and_incomplete_trace(self):
        self.fill("D01", "47.998")  # 48.000 at the upper boundary.
        self.fill("D02", "64.102")  # Touches 64.100, not entirely outside.
        self.fill("D03", "86.102000000001")
        self.fill("D04", "59.899")
        self.fill("C08", "0.001")
        self.fill("C14.01", "3.18", "0.02")
        self.fill("C05", "35.25")["量具编号"] = ""
        result = self.evaluate()
        self.assertEqual(result["counts"], dict(pending=24, within=3, outside=1, uncertain=2))
        self.assertEqual(result["source"], "模拟")
        rows = {r["mark"]: r for r in result["rows"]}
        self.assertEqual(rows["C08"]["interval"], ["0", "0.003"])
        self.assertEqual(rows["D03"]["status"], "outside")
        self.assertEqual(rows["C05"]["status"], "pending")
        self.assertEqual(rows["C05"]["interval_result"], "outside")
        self.assertEqual(rows["C05"]["missing"], ["量具编号"])

    def test_all_intervals_inside_never_release(self):
        for row in self.data:
            mid = (fa.D(row["下界"]) + fa.D(row["上界"])) / 2
            self.fill(row["编号"], str(mid), "0.0001")
        result = self.evaluate()
        self.assertEqual(result["counts"]["within"], 30)
        self.assertFalse(result["release"])
        self.assertTrue(result["process_holds"])

    def test_reject_requirements_and_column_tampering(self):
        for key in fa.FIXED:
            with self.subTest(key=key):
                current = self.data[0][key]
                self.data[0][key] += "!"
                self.reject()
                self.data[0][key] = current
        self.data.reverse()
        self.reject()
        self.data.reverse()
        self.fields.reverse()
        self.reject()
        self.fields.reverse()
        self.data.pop()
        self.reject()

    def test_reject_unsafe_or_impossible_fields(self):
        for column, val in (
            ("测得值", "=47+1"), ("测得值", "NaN"), ("测得值", "-0.1"),
            ("测得值", "0.1 mm"), ("扩展不确定度", "0"), ("扩展不确定度", "-1"),
            ("数据来源", "guess"), ("温度°C", "-274"), ("检验日期", "2026-02-29"),
            ("原始记录", " =HYPERLINK()"), ("工件号", "x\ny"),
        ):
            with self.subTest(column=column, value=val):
                self.fill("D01", "47.99")[column] = val
                self.reject()

    def test_reject_combined_pieces_and_mixed_data(self):
        self.fill("D01", "47.99")
        self.fill("D02", "64.0")["数据来源"] = "实测"
        self.reject()
        self.fill("D02", "64.0")["工件号"] = "TEST-2"
        self.reject()

    def test_reject_modified_report_even_without_spec_changes(self):
        self.report.write_bytes(self.report.read_bytes() + b"\n")
        self.reject()

    def test_reject_inconsistent_report(self):
        data = json.loads(self.report.read_text(encoding="utf8"))
        row = data["inspection"][0]
        for key, bad in (("unit", "μm"), ("hi", "49.99"), ("owner", "OP40"), ("datum", "A")):
            with self.subTest(key=key):
                original = row[key]
                row[key] = bad
                self.report.write_text(json.dumps(data), encoding="utf8")
                with self.assertRaises(ValueError):
                    fa.prepare(self.report, self.out)
                row[key] = original
        data["inspection"].append(row)
        self.report.write_text(json.dumps(data), encoding="utf8")
        with self.assertRaises(ValueError):
            fa.prepare(self.report, self.out)


if __name__ == "__main__":
    unittest.main()
