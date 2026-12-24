"""Rebuild the public teaching sheet when CAD extras are installed."""

from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from gbmech import bundle

SCRIPT = Path(__file__).resolve().parents[1] / "examples/surface_review.py"


def check(path):
    return subprocess.run(
        [sys.executable, "-I", "-B", "-S", SCRIPT, path, "--challenge"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class SurfaceReadbackTests(unittest.TestCase):
    def test_reject_other_svg(self):
        with TemporaryDirectory() as tmp:
            svg = Path(tmp) / "other.svg"
            svg.write_text("<svg/>", encoding="utf-8")
            self.assertEqual(check(svg).returncode, 2)

    @unittest.skipUnless(find_spec("OCP") and find_spec("ezdxf"), "drawing extras")
    def test_baseline_and_challenges(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "case"
            bundle.generate(folder)
            svg = folder / "drawing.svg"
            raw = svg.read_bytes()
            result = check(svg)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("Detected 6/6", result.stdout)
            self.assertEqual(svg.read_bytes(), raw)
            root = ET.fromstring(raw)
            prefix = "{http://www.w3.org/2000/svg}"
            g = root.find(prefix + "g[@id='C13']")
            g.find(prefix + "text").text = "Ra 3.2"
            changed = Path(tmp) / "copy.svg"
            ET.ElementTree(root).write(changed, encoding="utf-8")
            self.assertEqual(check(changed).returncode, 1)
            self.assertEqual(svg.read_bytes(), raw)
