"""Inspect actual saved DXF files, including edits that leave dimensions readable."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from gbmech.drawing import generate
from gbmech.dxf_review import review


SAMPLE = Path(__file__).resolve().parents[1] / "examples/spindle/spindle.step"
HAVE_DXF = importlib.util.find_spec("ezdxf") is not None


@unittest.skipUnless(HAVE_DXF, "Requires ezdxf")
class PlainDXF(unittest.TestCase):
    def setUp(self):
        import ezdxf

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.doc = ezdxf.new("R2013", units=4)
        space = self.doc.modelspace()
        dim = space.add_linear_dim((0, 20), (0, 0), (17.5, 5), text="<>")
        dim["dimlfac"] = 2.0
        dim.render()
        self.dim = dim.dimension
        space.add_text("<script>injected()</script>", height=1)
        space.add_mtext("note")
        self.src = self.folder / "sample.dxf"
        self.ref = self.folder / "requirements.json"
        self.ref.write_text(
            json.dumps(
                {
                    "requirements": {
                        "S": {
                            "handle": self.dim.dxf.handle,
                            "nominal": 35,
                            "points": [[0, 0], [17.5, 5]],
                            "template": "<>",
                        }
                    }
                }
            ),
            encoding="utf8",
        )

    def test_scaled_dimension_literal_and_html(self):
        self.doc.saveas(self.src)
        raw = self.src.read_bytes()
        out = self.folder / "drawing"
        record = review(self.src, out, projection=self.ref)
        self.assertEqual(record["issues"], [])
        self.assertEqual(record["dimensions"][0]["raw"], 17.5)
        self.assertEqual(record["dimensions"][0]["measured"], 35)
        self.assertEqual(record["controls"][0]["measured"], [35])
        self.assertFalse(record["release"])
        self.assertEqual(
            record, json.loads((out / "dxf-review.json").read_text("utf8"))
        )
        html = (out / "dxf-review.html").read_text("utf8")
        self.assertNotIn("<script>injected()", html)
        self.assertIn("&lt;script&gt;injected()", html)
        with self.assertRaises(FileExistsError):
            review(self.src, out)
        self.assertEqual(raw, self.src.read_bytes())
        self.dim.dxf.text = "35"
        self.doc.saveas(self.src)
        report = review(self.src, self.folder / "explicit")
        self.assertIn("literal_text", [r["code"] for r in report["warnings"]])
        self.assertIn("no_requirements", [r["code"] for r in report["warnings"]])

    def test_missing_geometry_and_wrong_scale(self):
        self.dim.dxf.geometry = "*D404"
        override = self.dim.override()
        override["dimlfac"] = 1.0
        override.commit()
        self.dim.dxf.defpoint3 = (19.5, 5)
        self.doc.saveas(self.src)
        report = review(self.src, self.folder / "bad", projection=self.ref)
        self.assertIn("nominal", [i["code"] for i in report["issues"]])
        self.assertIn("empty_graphics", [w["code"] for w in report["warnings"]])


@unittest.skipUnless(
    HAVE_DXF and importlib.util.find_spec("OCP"), "Requires the drawing extra"
)
class SampleEdits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.work.cleanup)
        cls.folder = Path(cls.work.name)
        cls.model = generate(SAMPLE, cls.folder, example=True)
        cls.ref = cls.folder / "projection.json"

    def edit(self, mutate):
        import ezdxf

        with tempfile.TemporaryDirectory() as root:
            doc = ezdxf.readfile(self.folder / "drawing.dxf")
            dim = doc.entitydb[self.model["annotation_handles"]["C05"][0]]
            mutate(doc, dim)
            edited = Path(root) / "modified.dxf"
            doc.saveas(edited)
            return review(edited, Path(root), projection=self.ref)

    def test_annotation_coverage(self):
        report = review(self.folder / "drawing.dxf", self.folder, projection=self.ref)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["summary"]["controls"], 20)
        self.assertEqual(report["summary"]["dimensions"], 13)
        self.assertEqual(report["outlines"]["actual"], 30)
        self.assertEqual(report["summary"]["center_candidates"], 3)
        self.assertEqual(report["summary"]["cut_candidates"], 2)

    def test_remove_groove_location(self):
        report = self.edit(lambda doc, dim: doc.modelspace().delete_entity(dim))
        self.assertIn(
            ("C05", "missing_entity"), [(r["ref"], r["code"]) for r in report["issues"]]
        )

    def test_block_only(self):
        def mutate(doc, dim):
            label = dim.get_geometry_block().query("TEXT")[0]
            label.dxf.text = "35±0.50"

        report = self.edit(mutate)
        self.assertEqual(
            [("C05", "display")], [(r["ref"], r["code"]) for r in report["issues"]]
        )

    def test_override_and_stale_display(self):
        def mutate(doc, dim):
            dim.dxf.text = "36±0.05"
            dim.get_geometry_block().query("TEXT")[0].dxf.text = "36±0.05"

        report = self.edit(mutate)
        self.assertIn("literal_text", [r["code"] for r in report["warnings"]])
        codes = [r["code"] for r in report["issues"] if r["ref"] == "C05"]
        self.assertTrue({"display_value", "template", "display"}.issubset(codes))

    def test_wrong_measurement_with_unchanged_text(self):
        def mutate(doc, dim):
            dim.dxf.defpoint2 = (239, 180)

        report = self.edit(mutate)
        self.assertIn(
            "nominal", [r["code"] for r in report["issues"] if r["ref"] == "C05"]
        )

    def test_shift_origins_without_changing_measurement(self):
        def mutate(doc, dim):
            dim.dxf.defpoint2 = (239, 180)
            dim.dxf.defpoint3 = (274, 180)

        report = self.edit(mutate)
        self.assertEqual(["origins"], [r["code"] for r in report["issues"]])

    def test_broken_projection_and_symbol(self):
        def mutate(doc, dim):
            ms = doc.modelspace()
            ms.delete_entity(ms.query("LINE[layer=='VISIBLE']")[0])
            ms.delete_entity(ms.query("LINE[layer=='AXIS']")[0])
            ms.query("TEXT[layer=='SYMBOL']")[0].dxf.text = "0.9"

        report = self.edit(mutate)
        self.assertEqual(report["outlines"]["missing"], 1)
        self.assertTrue(
            {"outline", "linework", "symbol_text"}.issubset(
                {r["code"] for r in report["issues"]}
            )
        )


if __name__ == "__main__":
    unittest.main()
