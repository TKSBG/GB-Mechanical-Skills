"""Check actual reconstructions, deliberately incomplete plans and scaling."""

from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
import runpy
import tempfile
import unittest

from gbmech.shaft import _validate, generate


HERE = Path(__file__).resolve().parents[1] / "examples/shaft"
SPEC = json.loads((HERE / "intent.json").read_text(encoding="utf-8"))
HAVE_GEOMETRY = find_spec("OCP") is not None and find_spec("ezdxf") is not None


class ShaftIntentTests(unittest.TestCase):
    def test_groove_width_chain_and_location(self):
        rows = _validate(SPEC)
        self.assertEqual(rows[2]["limits_mm"], [63.72, 64.28])
        self.assertEqual(rows[2]["chain"], ["-L03", "-L02", "+L01", "-L04", "-L05"])
        self.assertEqual(rows[3]["limits_mm"], [5.97, 6.03])

    def test_missing_or_redundant_location(self):
        spec = deepcopy(SPEC)
        spec["axial"].pop(3)
        with self.assertRaisesRegex(ValueError, "independent"):
            _validate(spec)
        spec["axial"].append(
            dict(id="L06", length=68, lower=-0.1, upper=0.1, **{"from": 0, "to": 2})
        )
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            _validate(spec)

    def test_reject_invalid_controls(self):
        for mutation in [
            {"id": "OD01"},
            {"id": 'bad"'},
            {"lower": 0.1},
            {"length": 1.12345},
            {"to": -1},
            {"from": False},
            {"length": float("nan")},
            {"unknown": 1},
        ]:
            with self.subTest(mutation=mutation):
                spec = deepcopy(SPEC)
                spec["axial"][0].update(mutation)
                with self.assertRaises(ValueError):
                    _validate(spec)
        spec = deepcopy(SPEC)
        spec["bore"]["diameter"] = 36
        with self.assertRaisesRegex(ValueError, "Wall"):
            _validate(spec)
        spec = deepcopy(SPEC)
        spec["axial"][0]["lower"] = -64
        with self.assertRaisesRegex(ValueError, "vanish"):
            _validate(spec)


@unittest.skipUnless(HAVE_GEOMETRY, "Optional CAD dependencies")
class ShaftProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.directory = Path(folder.name)
        cls.hollow = cls.directory / "sample.step"
        cls.solid = cls.directory / "solid.step"
        sample = runpy.run_path(str(HERE / "make_step.py"))["write_step"]
        sample(cls.hollow)
        sample(cls.solid, hollow=False)

    def make(self, spec, name, solid=False):
        plan = self.directory / (name + ".json")
        plan.write_text(json.dumps(spec), encoding="utf8")
        return generate(
            self.solid if solid else self.hollow, plan, self.directory / name
        )

    def test_real_dxf(self):
        import ezdxf

        result = self.make(SPEC, "hollow")
        self.assertEqual(result["dimension_count"], 11)
        self.assertEqual(result["verified_stations_mm"][3], [132, 138, 36])
        self.assertEqual(result["views"]["section"]["origin"], [103, -29, 52])
        self.assertEqual(result["bore_mm"], 22)
        self.assertFalse(result["release"])
        out = self.directory / "hollow"
        doc = ezdxf.readfile(out / "drawing.dxf")
        self.assertTrue(list(doc.modelspace().query("LINE[layer=='SECTION']")))
        for entity in doc.modelspace().query("DIMENSION"):
            name = entity.get_xdata("GBMECH")[0].value
            self.assertEqual(result["annotation_handles"][name], [entity.dxf.handle])
            self.assertAlmostEqual(
                entity.get_measurement(), result["requirements"][name]["nominal"]
            )
        with self.assertRaises(FileExistsError):
            generate(self.hollow, HERE / "intent.json", out)

    def test_reverse_solid(self):
        spec = deepcopy(SPEC)
        spec.update(axis="-X", bore=None)
        spec["outside"].reverse()
        for row in spec["axial"]:
            for k in ("from", "to"):
                row[k] = 5 - row[k]
        result = self.make(spec, "reversed", solid=True)
        self.assertEqual(result["verified_stations_mm"][0], [0, 38, 42])
        self.assertEqual(result["dimension_count"], 10)
        self.assertEqual(set(result["views"]), {"front", "left"})
        self.assertEqual(result["bore_mm"], 0)

    def test_geometry_mismatches(self):
        for key, mutation in [
            ("axial", {"length": 175.99}),
            ("outside", {"diameter": 46.01}),
            ("bore", {"diameter": 23}),
            ("axis", "+Y"),
        ]:
            with self.subTest(key=key):
                spec = deepcopy(SPEC)
                if key == "axis":
                    spec[key] = mutation
                elif key == "bore":
                    spec[key].update(mutation)
                else:
                    spec[key][0].update(mutation)
                with self.assertRaises(ValueError):
                    self.make(spec, key)
                self.assertFalse((self.directory / key).exists())

    def test_scaled_cylinder(self):
        import ezdxf
        from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
        from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer

        spec = deepcopy(SPEC)
        spec.update(
            axis="+Z",
            bore=None,
            notes=[],
            outside=spec["outside"][:1],
            axial=spec["axial"][:1],
        )
        spec["axial"][0].update(length=420, to=1)
        path = self.directory / "long.step"
        writer = STEPControl_Writer()
        writer.Transfer(BRepPrimAPI_MakeCylinder(23, 420).Shape(), STEPControl_AsIs)
        writer.Write(str(path))
        intent = self.directory / "long.json"
        intent.write_text(json.dumps(spec), encoding="utf8")
        out = self.directory / "long"
        result = generate(path, intent, out)
        self.assertEqual(result["scale"], 0.5)
        doc = ezdxf.readfile(out / "drawing.dxf")
        self.assertEqual(
            [
                round(d.get_measurement() * d.override()["dimlfac"], 6)
                for d in doc.modelspace().query("DIMENSION")
            ],
            [420, 46],
        )
