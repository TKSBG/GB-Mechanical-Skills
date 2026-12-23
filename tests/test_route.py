"""Synthetic, translated projection records for the routing heuristics."""

import unittest

from gbmech.route import suggest


def model(box, *faces):
    return dict(
        units="mm",
        solid_count=1,
        bounds_mm=box,
        size_mm=[b - a for a, b in zip(box, box[3:])],
        cylinders=list(faces),
    )


def cylinder(center, axis, *, box=None, span=360, diameter=10):
    return dict(
        origin=center,
        axis=axis,
        internal=box is None,
        angular_span_deg=span,
        diameter_mm=diameter,
        bounds_mm=box,
    )


class RouteTests(unittest.TestCase):
    def test_reversed_axis_and_axial_offset(self):
        box = [90, 30, -35, 210, 50, -15]
        data = model(
            box,
            cylinder([95, 40, -25], [-1, 0, 0], box=box, diameter=20),
            cylinder([212, 40, -25], [1, 0, 0]),
        )
        answer = suggest(data)
        self.assertEqual(answer["route_type"], "回转轴套")
        self.assertEqual(answer["evidence"]["offset_axes"], 0)
        self.assertFalse(answer["release"])

    def test_tilted_axis_not_a_coordinate_index(self):
        box = [-10, -10, -5, 10, 10, 5]
        data = model(
            box,
            cylinder([0, 0, 0], [1, 1, 0], box=box),
            cylinder([2, 2, 0], [-1, -1, 0], diameter=4),
        )
        self.assertEqual(suggest(data)["route_type"], "回转轴套")

    def test_offset_bores_share_an_axis_with_their_recess(self):
        box = [0, 0, 0, 100, 100, 12]
        data = model(
            box,
            cylinder([50, 50, 0], [0, 0, 1], box=box, diameter=100),
            cylinder([15, 25, 0], [0, 0, 1]),
            cylinder([15, 25, 10], [0, 0, -1], diameter=12),
        )
        answer = suggest(data)
        self.assertEqual(answer["route_type"], "回转件带偏置孔")
        self.assertEqual(answer["evidence"]["offset_axes"], 1)
        self.assertFalse(answer["release"])

    def test_plate_identification_needs_distinct_full_axes(self):
        data = model(
            [10, 100, -100, 22, 260, 20],
            cylinder([0, 145, -65], [1, 0, 0]),
            cylinder([30, 145, -65], [-1, 0, 0], diameter=14),
            cylinder([0, 180, -25], [1, 0, 0], span=180),
        )
        self.assertEqual(suggest(data)["route_type"], "复杂或非回转")
        data["cylinders"].append(cylinder([0, 199, -10], [1, 0, 0]))
        answer = suggest(data)
        self.assertEqual(answer["route_type"], "板状多孔")
        self.assertEqual(answer["evidence"]["short_axis"], "X")
        self.assertEqual(answer["evidence"]["partial_faces"], 1)
        self.assertEqual(answer["evidence"]["distinct_inner_axes"], 2)
        self.assertTrue(answer["steps"] and answer["holds"])
        self.assertFalse(answer["release"])
        data["cylinders"][-1]["axis"] = [1, 1, 0]
        self.assertEqual(suggest(data)["route_type"], "复杂或非回转")

    def test_block_with_a_boss_is_not_a_turning_envelope(self):
        body = model(
            [0, 0, 0, 80, 70, 30],
            cylinder([10, 10, 0], [0, 0, 1], box=[5, 5, 20, 15, 15, 30]),
        )
        self.assertEqual(suggest(body)["route_type"], "复杂或非回转")

    def test_cropped_cylinder_and_eccentric_steps(self):
        box = [0, 0, 0, 20, 20, 20]
        data = model(box, cylinder([10, 10, 0], [0, 0, 1], box=box, diameter=22))
        self.assertEqual(suggest(data)["route_type"], "复杂或非回转")
        data["cylinders"] = [
            cylinder([10, 10, 0], [0, 0, 1], box=[0, 0, 0, 20, 20, 12], diameter=20),
            cylinder([11, 10, 0], [0, 0, 1], box=[6, 5, 12, 16, 15, 20]),
        ]
        self.assertEqual(suggest(data)["route_type"], "复杂或非回转")

    def test_malformed_evidence(self):
        body = model([0, 0, 0, 40, 50, 60])
        for replacement in (
            dict(units="in"),
            dict(solid_count=2),
            dict(size_mm=[1, 2, 3]),
            dict(cylinders=[cylinder([0] * 3, [0] * 3)]),
            dict(cylinders=[cylinder([0] * 3, [0, 0, 1], span=float("nan"))]),
        ):
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                suggest({**body, **replacement})


if __name__ == "__main__":
    unittest.main()
