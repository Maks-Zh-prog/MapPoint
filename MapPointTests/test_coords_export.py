import json
import unittest
from types import SimpleNamespace
import numpy as np

from MapPoint.MapPointExport.coords_export import (
    extract_contour_points,
    extract_pixel_coords,
    format_coordinates,
)


class CoordsExportTests(unittest.TestCase):
    def setUp(self):
        labels = np.array([
            [0, 0, 1],
            [0, 1, 1],
        ], dtype=np.int32)
        contours = [
            {
                "component_id": 0,
                "points": [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)],
                "is_hole": False,
            },
            {
                "component_id": 1,
                "points": [(2, 0), (3, 0), (3, 2), (1, 2), (1, 1), (2, 1)],
                "is_hole": False,
            },
        ]
        self.result = SimpleNamespace(component_labels=labels, contours=contours)

    def test_extract_pixel_coords(self):
        pts = extract_pixel_coords(self.result.component_labels, 0)
        self.assertEqual(pts, [(0, 0), (1, 0), (0, 1)])

    def test_format_contour_js_and_python(self):
        js_text, count = format_coordinates(
            self.result, component_id=0, mode="contour", fmt="js_array", var_name="reg_a"
        )
        self.assertEqual(count, 6)
        self.assertEqual(js_text, "const reg_a = [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2], [0, 2]];\n")

        py_text, _ = format_coordinates(
            self.result, component_id=0, mode="contour", fmt="python_list", var_name="reg_a"
        )
        self.assertEqual(py_text, "reg_a = [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)]\n")

    def test_format_pixels_json_and_csv(self):
        json_text, count = format_coordinates(
            self.result, component_id=1, mode="pixels", fmt="json", var_name="reg_b"
        )
        self.assertEqual(count, 3)
        data = json.loads(json_text)
        self.assertEqual(data["points"], [[2, 0], [1, 1], [2, 1]])

        csv_text, _ = format_coordinates(
            self.result, component_id=1, mode="pixels", fmt="csv"
        )
        self.assertEqual(csv_text, "x,y\n2,0\n1,1\n2,1\n")


if __name__ == "__main__":
    unittest.main()
