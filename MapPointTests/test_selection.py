import unittest
import numpy as np
from MapPoint.MapPointCore.selection import component_at


class SelectionTests(unittest.TestCase):
    def test_returns_component_under_pixel(self):
        labels = np.array([[4, 4], [8, 9]], dtype=np.int32)
        self.assertEqual(component_at(labels, 1, 0), 4)
        self.assertEqual(component_at(labels, 0, 1), 8)

    def test_outside_image_returns_none(self):
        labels = np.zeros((2, 2), dtype=np.int32)
        self.assertIsNone(component_at(labels, -1, 0))
        self.assertIsNone(component_at(labels, 2, 0))

    def test_requires_2d_labels(self):
        with self.assertRaises(ValueError):
            component_at(np.zeros((2, 2, 3)), 0, 0)


if __name__ == "__main__":
    unittest.main()
