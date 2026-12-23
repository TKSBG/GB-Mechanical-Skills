"""Geometry independent of CAD, plus real DS-002 integration when extras exist."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from gbmech import balloons, bundle


class GeometryTest(unittest.TestCase):
    def test_signed_clearance(self):
        line = ((0, 0), (10, 0), 0.1)
        # Crossing despite clear endpoints, tangency, separation, collinear overlap.
        self.assertLess(balloons._gap(line, ((4, -5), (4, 5), 0.2)), 0)
        self.assertAlmostEqual(balloons._gap(line, ((3, 5), (3, 5), 4.9)), 0)
        self.assertAlmostEqual(balloons._gap(line, ((13, 4), (13, 4), 2)), 2.9)
        self.assertLess(balloons._gap(line, ((8, 0), (12, 0), 0.1)), 0)

    def test_wrong_input(self):
        with self.assertRaises(ValueError):
            balloons._sheet("<svg/>")
        with self.assertRaises(ValueError):
            balloons._links(b"[]")


@unittest.skipUnless(importlib.util.find_spec("OCP") and importlib.util.find_spec("ezdxf"),
                     "optional drawing extras")
class BalloonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name)
        case = cls.base / "case"
        bundle.generate(case)
        cls.svg = case / "drawing.svg"
        cls.trace = case / "trace.json"

    def test_coverage(self):
        out = self.base / "overlay"
        result = balloons.generate(self.svg, self.trace, out)
        self.assertEqual(result, json.loads((out / "balloons.json").read_text("utf8")))
        self.assertFalse(result["release"])
        self.assertEqual(result["holds"], [])
        self.assertEqual(result["coverage"], dict(expected=20, balloons=20, checks=30,
                                                  missing=[], extra=[]))
        self.assertGreaterEqual(result["clearance"]["minimum_mm"], balloons.MARGIN)
        root = ET.parse(out / "balloons.svg").getroot()
        labels = [e.findtext(balloons.NS + "text") for e in root.findall(balloons.NS + "g")
                  if e.get("id").startswith("balloon-")]
        self.assertCountEqual(labels, balloons.POSITIONS)
        with (out / "balloons.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r["check"] for r in rows}), 30)
        self.assertEqual(len({r["surface"] for r in rows if r["balloon"] == "C14"}), 11)
        with self.assertRaises(FileExistsError):
            balloons.generate(self.svg, self.trace, out)

    def test_wrong_revision_or_links(self):
        with self.assertRaises(ValueError):
            balloons._sheet(self.svg.read_text("utf8").replace("206±0.10", "207±0.10"))
        rows = json.loads(self.trace.read_text("utf8"))
        for change in ({"operation": "OP90"}, {"checks": []}, {"handles": rows[1]["handles"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                balloons._links(json.dumps([dict(rows[0], **change)] + rows[1:]).encode())

    def test_interference_is_reported(self):
        with patch.dict(balloons.POSITIONS, C01=balloons.POSITIONS["C02"]):
            result = balloons.generate(self.svg, self.trace, self.base / "blocked")
        self.assertEqual(result["clearance"]["blocked"], ["C01", "C02"])
        self.assertLess(result["clearance"]["minimum_mm"], 0)
        self.assertTrue(result["holds"])
        self.assertFalse(result["release"])
