import unittest
import numpy as np
from MapPoint.MapPointCore.refine_source import boundary_band, bilateral_for_measurement, refine_source_for

class RefineSourceTests(unittest.TestCase):
    def test_band_marks_both_sides_and_dilates(self):
        labels = np.zeros((9, 9), dtype=np.int32)
        labels[:, 4:] = 1
        band = boundary_band(labels, radius=2)
        self.assertTrue(band[:, 1:7].all())
        self.assertFalse(band[:, 0:1].any())
        self.assertFalse(band[:, 7:9].any())

    def test_outside_band_is_byte_identical(self):
        rng = np.random.default_rng(4)
        src = rng.integers(0, 256, (12, 13, 4), dtype=np.uint8)
        band = np.zeros((12, 13), dtype=bool)
        band[5:7, 5:8] = True
        result = bilateral_for_measurement(src, band, radius=2)
        np.testing.assert_array_equal(result.data[~band], src[~band])
        np.testing.assert_array_equal(src, src.copy())

    def test_hard_edge_is_not_blurred_across(self):
        src = np.zeros((9, 9, 4), dtype=np.uint8)
        src[:, :, 3] = 255
        src[:, 5:, :3] = 240
        labels = np.zeros((9, 9), dtype=np.int32)
        labels[:, 5:] = 1
        result = refine_source_for(src, labels, radius=4)
        # Large cross-edge colour contrast makes cross-boundary range weights tiny.
        self.assertEqual(int(result.data[4, 4, 0]), 0)
        self.assertGreater(int(result.data[4, 5, 0]), 230)

    def test_invalid_label_shape(self):
        src = np.zeros((3, 4, 4), dtype=np.uint8)
        with self.assertRaises(ValueError):
            refine_source_for(src, np.zeros((4, 4), dtype=np.int32))

if __name__ == "__main__":
    unittest.main()
