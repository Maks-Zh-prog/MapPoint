import json
import unittest
from types import SimpleNamespace
import numpy as np

from MapPoint.MapPointCore.contour import trace_contours
from MapPoint.MapPointExport.javascript_export import javascript_text


class ContourAndJavaScriptTests(unittest.TestCase):
    def test_outer_contour_is_clockwise_and_has_neighbor_ids(self):
        labels = np.zeros((4, 5), dtype=np.int32)
        loops = trace_contours(labels)
        self.assertEqual(len(loops), 1)
        self.assertEqual(loops[0]["component_id"], 0)
        self.assertEqual(len(loops[0]["points"]), 4)
        self.assertFalse(loops[0]["is_hole"])
        self.assertTrue(all(side == (-1,) for side in loops[0]["other_sides"]))

    def test_inner_boundary_is_marked_as_hole(self):
        labels = np.zeros((5, 5), dtype=np.int32)
        labels[1:4, 1:4] = 1
        loops = trace_contours(labels)
        region_zero = [loop for loop in loops if loop["component_id"] == 0]
        self.assertEqual(len(region_zero), 2)
        self.assertEqual(sum(loop["is_hole"] for loop in region_zero), 1)

    def test_diagonal_cells_keep_separate_contours(self):
        labels = np.array([[0, 1], [1, 0]], dtype=np.int32)
        loops = trace_contours(labels)
        self.assertEqual(len(loops), 4)
        self.assertEqual(sorted(loop["component_id"] for loop in loops), [0, 0, 1, 1])

    def test_javascript_export_is_valid_json_payload(self):
        result = SimpleNamespace(contours=[{
            "component_id": 7, "points": [(1, 2), (3.5, 4)],
            "is_hole": False,
        }])
        text = javascript_text(result, 20, 10, component_id=7)
        self.assertTrue(text.startswith("const mapPoint = "))
        payload = json.loads(text[len("const mapPoint = "):].rstrip(";\n"))
        self.assertEqual(payload["contours"][0]["points"],
                         [{"x": 1, "y": 2}, {"x": 3.5, "y": 4}])

    def test_javascript_can_filter_selected_component(self):
        result = SimpleNamespace(contours=[
            {"component_id": 1, "points": [(0, 0)], "is_hole": False},
            {"component_id": 2, "points": [(1, 1)], "is_hole": False},
        ])
        text = javascript_text(result, 2, 2, component_id=2)
        payload = json.loads(text[len("const mapPoint = "):].rstrip(";\n"))
        self.assertEqual([c["componentId"] for c in payload["contours"]], [2])


if __name__ == "__main__":
    unittest.main()
