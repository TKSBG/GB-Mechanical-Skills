"""Exercise the real exchange files and kernel rather than a mocked viewer."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from gbmech.drawing import FILES, SPINDLE_SHA256, generate


SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "spindle"
STEP = SAMPLE / "spindle.step"
HAVE_GEOMETRY = bool(
    importlib.util.find_spec("OCP") and importlib.util.find_spec("ezdxf")
)


class InputTests(unittest.TestCase):
    def test_example_does_not_trust_a_matching_filename(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            impostor = root / STEP.name
            impostor.write_bytes(STEP.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "DS-002"):
                generate(impostor, root / "draft", example=True)
            self.assertFalse((root / "draft").exists())

    def test_existing_output_is_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            other = root / "drawing.svg"
            other.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                generate(STEP, root)
            self.assertEqual(other.read_text(encoding="utf-8"), "keep")
            self.assertFalse((root / "drawing.dxf").exists())


@unittest.skipUnless(HAVE_GEOMETRY, "Requires cadquery-ocp and ezdxf")
class DrawingTests(unittest.TestCase):
    def test_spindle_projection_and_annotation_links(self):
        import ezdxf

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "投影 01"
            m = generate(STEP, root, example=True)
            self.assertEqual(set(p.name for p in root.iterdir()), set(FILES))
            self.assertEqual(
                m, json.loads((root / "projection.json").read_text("utf-8"))
            )
            self.assertEqual(m["source_sha256"], SPINDLE_SHA256)
            self.assertEqual(m["size_mm"], [86, 86, 206])
            self.assertFalse(m["release"])
            self.assertEqual(
                [s["diameter_mm"] for s in m["cylinders"] if s["internal"]], [24]
            )
            self.assertEqual(m["verified_stations_mm"][4], [164, 171, 44])
            self.assertEqual(len(m["views"]["section"]["visible"]), 26)
            self.assertEqual(len(m["views"]["section"]["section"]), 28)
            self.assertEqual(len(m["views"]["left"]["visible"]), 4)

            controls = set(
                json.loads((SAMPLE / "plan.json").read_text("utf-8"))["controls"]
            )
            self.assertEqual(set(m["annotation_handles"]), controls)
            doc = ezdxf.readfile(root / "drawing.dxf")
            audit = doc.audit()
            self.assertFalse(audit.has_errors or audit.has_fixes)
            entities = doc.modelspace()
            self.assertEqual(len(entities.query("DIMENSION")), 13)
            self.assertEqual(len(entities.query("CIRCLE[layer=='VISIBLE']")), 4)
            self.assertGreater(len(entities.query("LINE[layer=='SECTION']")), 20)
            dims = {}
            for entity in entities.query("DIMENSION"):
                name = entity.get_xdata("GBMECH")[0].value
                self.assertIn(entity.dxf.handle, m["annotation_handles"][name])
                self.assertTrue(list(entity.virtual_entities()))
                dims[name] = round(entity.get_measurement(), 7)
            self.assertEqual(
                [dims[f"D{i:02}"] for i in range(1, 7)], [48, 64, 86, 60, 44, 50]
            )
            self.assertEqual(
                [dims[f"C{i:02}"] for i in range(1, 8)], [206, 40, 86, 24, 35, 7, 24]
            )
            svg = ElementTree.parse(root / "drawing.svg")
            self.assertEqual(svg.getroot().attrib["width"], "420mm")
            self.assertEqual(svg.getroot().attrib["height"], "297mm")
            self.assertEqual({g.attrib["id"] for g in svg.findall(".//{*}g")}, controls)

    def test_off_origin_box_and_assembly_refusal(self):
        from OCP.BRep import BRep_Builder
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
        from OCP.gp import gp_Pnt
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
        from OCP.TopoDS import TopoDS_Compound

        def export(shape, path):
            writer = STEPControl_Writer()
            self.assertEqual(writer.Transfer(shape, STEPControl_AsIs), IFSelect_RetDone)
            self.assertEqual(writer.Write(str(path)), IFSelect_RetDone)

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            block = BRepPrimAPI_MakeBox(gp_Pnt(-110, 15, 50), 90, 48, 12).Shape()
            export(block, root / "part.stp")
            m = generate(root / "part.stp", root / "sheet")
            self.assertEqual(m["bounds_mm"], [-110, 15, 50, -20, 63, 62])
            self.assertEqual(m["size_mm"], [90, 48, 12])
            self.assertEqual(m["cylinders"], [])
            self.assertAlmostEqual(m["volume_mm3"], 90 * 48 * 12)
            for key, size in {
                "front": [90, 12],
                "left": [48, 12],
                "top": [90, 48],
                "section": [90, 12],
            }.items():
                coords = [
                    p for edge in m["views"][key]["visible"] for p in edge["points"]
                ]
                self.assertEqual([max(c) - min(c) for c in zip(*coords)], size)
                self.assertEqual([max(c) + min(c) for c in zip(*coords)], [0, 0])

            group = TopoDS_Compound()
            builder = BRep_Builder()
            builder.MakeCompound(group)
            builder.Add(group, block)
            builder.Add(group, BRepPrimAPI_MakeBox(1, 2, 3).Shape())
            export(group, root / "assembly.step")
            with self.assertRaisesRegex(ValueError, "one valid solid"):
                generate(root / "assembly.step", root / "bad")
            self.assertFalse((root / "bad").exists())

    def test_generic_mode_never_assumes_the_example_intent(self):
        import ezdxf

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            m = generate(STEP, root)
            self.assertFalse(m["example"])
            self.assertEqual(m["dimension_count"], 0)
            self.assertEqual(m["annotation_handles"], {})
            self.assertEqual(set(m["views"]), {"front", "left", "top", "section"})
            self.assertGreater(len(m["views"]["front"]["hidden"]), 0)
            self.assertNotIn("DS-002", (root / "drawing.svg").read_text("utf8"))
            doc = ezdxf.readfile(root / "drawing.dxf")
            self.assertGreater(len(doc.modelspace().query("*[layer=='HIDDEN']")), 0)


if __name__ == "__main__":
    unittest.main()
