"""Exercise the skill's standalone calculations through its public dispatch."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


SKILL = Path(__file__).resolve().parents[1] / "skills/mechanical-engineering-drawing"


def example(tool):
    filename = SKILL / "assets/advanced" / (tool + ".json")
    request = json.loads(filename.read_text(encoding="utf-8"))
    if request["tool"] != tool:
        raise ValueError("Mismatched example name")
    return request["data"]


def calculate(tool, data):
    with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
        from analysis_tools import calculate as dispatch

        report = dispatch({"tool": tool, "data": data})
    if report["release"] is not False:
        raise AssertionError("Analysis must not approve production")
    json.dumps(report, allow_nan=False)
    return report["result"]


class AdvancedTests(unittest.TestCase):
    def test_supplied_examples(self):
        expected = {
            "assembly_variation": "review",
            "datum_designer": "candidate",
            "fea_sensitivity": "exceeds",
            "fit_selector": "candidate",
            "gdt_designer": "conflict",
            "process_capability": "review",
            "tolerance_allocator": "candidate",
            "tolerance_optimizer": "candidate",
            "tolerance_stack": "conflict",
        }
        for tool, status in expected.items():
            with self.subTest(tool=tool):
                self.assertEqual(calculate(tool, example(tool))["status"], status)

    def test_explicit_fit_limits(self):
        data = example("fit_selector")
        data["nominal"] = 180
        result = calculate("fit_selector", data)
        self.assertIn("nominal", result["scope"])
        self.assertEqual(result["inputs"]["nominal"], 180)
        self.assertEqual(result["feasible_indices"], [0, 2])
        self.assertEqual(result["candidates"][0]["min_net"], 0.007)

    def test_flatness_repeats(self):
        points = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 1, 0]]
        control = dict(
            id="A", function="support", kind="flatness", tolerance=0.01, points=points
        )
        data = {"controls": [control]}
        result = calculate("gdt_designer", data)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["controls"][0]["sample_zone_width"], 0)
        points[1] = points[0]
        with self.assertRaises(ValueError):
            calculate("gdt_designer", data)

    def test_unverified_kind(self):
        data = example("gdt_designer")
        data["controls"][0]["tolerance"] = 0.1
        self.assertEqual(calculate("gdt_designer", data)["status"], "candidate")
        del data["controls"][0]["kind"]
        self.assertEqual(calculate("gdt_designer", data)["status"], "review")

    def test_single_and_coupled_perturbations(self):
        data = example("fea_sensitivity")
        data["limits"]["deflection_mm"][0] = None
        a, b = calculate("fea_sensitivity", data)["rows"]
        self.assertAlmostEqual(a["slope"]["deflection_mm"], -0.02)
        self.assertEqual(b["violations"], ["deflection_mm"])
        self.assertEqual(b["kind"], "coupled")
        self.assertNotIn("slope", b)

    def test_invalid_requests(self):
        for field, value in [
            ("baseline", None),
            ("runs", [{}]),
            ("runs", {}),
            ("limits", {"deflection_mm": None}),
            ("limits", {"deflection_mm": [None, None]}),
            ("limits", {"deflection_mm": [0.05, 0.01]}),
            ("limits", {"unknown": [0, 1]}),
        ]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                data = example("fea_sensitivity")
                data[field] = value
                calculate("fea_sensitivity", data)
        data = example("fea_sensitivity")
        data["limit"] = data.pop("limits")
        with self.assertRaises(ValueError):
            calculate("fea_sensitivity", data)

    def test_cases_need_distinct_names(self):
        for key in [None, "", " ", "example-B"]:
            data = example("fea_sensitivity")
            run = data["runs"][0]
            if key is None:
                del run["id"]
            else:
                run["id"] = key
            with self.subTest(key=key), self.assertRaises(ValueError):
                calculate("fea_sensitivity", data)

    def test_nonfinite_inputs_deltas_and_slopes(self):
        for a, b in [(0, float("inf")), (0, 10**400), (-1e308, 1e308), (0, 1e-320)]:
            data = example("fea_sensitivity")
            data["baseline"]["inputs"]["thickness_mm"] = a
            data["runs"][0]["inputs"]["thickness_mm"] = b
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                calculate("fea_sensitivity", data)
