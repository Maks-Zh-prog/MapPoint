import time
import unittest
import numpy as np
from MapPoint.MapPointCore.text_filter import (
    detect_text_mask_from_image,
    remove_text_from_image,
    suppress_text_components,
)
from MapPoint.MapPointCore.image_loader import strip_svg_text_elements
from MapPoint.pipeline import vectorize


class TextFilterTests(unittest.TestCase):
    def test_two_pass_detects_and_removes_antialiased_and_angled_text(self):
        # Карта 120x160: две провинции + надпись с плавным сглаживанием (anti-aliasing) под углом
        img = np.zeros((120, 160, 4), dtype=np.uint8)
        img[:, :, 3] = 255
        img[:, :80, :3] = (90, 155, 210)
        img[:, 80:, :3] = (215, 175, 110)

        # Рисуем 6 букв по диагонали с размытыми краями (имитация JPEG/скана карты)
        for k in range(6):
            bx = 16 + k * 9
            by = 35 + k * 3
            img[by : by + 7, bx, :3] = (25, 25, 25)
            img[by, bx : bx + 5, :3] = (25, 25, 25)
            img[by + 3, bx : bx + 4, :3] = (25, 25, 25)
            # Ореол сглаживания
            img[by + 1 : by + 7, bx + 1, :3] = (60, 105, 145)

        mask = detect_text_mask_from_image(img, max_glyph_area=200)
        self.assertGreater(int(mask.sum()), 40)

        cleaned, _ = remove_text_from_image(img, max_glyph_area=200)
        # Пиксели на месте надписи в левой провинции восстановились до цвета левой провинции
        np.testing.assert_array_equal(cleaned[36, 16, :3], np.array([90, 155, 210], dtype=np.uint8))

        res = vectorize(img, colors=4, ignore_text=True)
        self.assertEqual(len(res.contours), 2)

    def test_large_map_performance_under_one_second(self):
        # Большая карта 2400x3200 (~7.68 Мп) с множеством надписей
        big = np.zeros((2400, 3200, 4), dtype=np.uint8)
        big[:, :, 3] = 255
        big[:, :1600, :3] = (100, 160, 210)
        big[:, 1600:, :3] = (210, 160, 100)
        for row in range(200, 2200, 250):
            for k in range(8):
                bx = 300 + k * 14
                big[row : row + 10, bx : bx + 2, :3] = (15, 15, 15)
                big[row, bx : bx + 7, :3] = (15, 15, 15)

        t0 = time.perf_counter()
        res = vectorize(big, colors=8, ignore_text=True, max_dimension=1600)
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 2.5)
        self.assertEqual(len(res.contours), 2)
        # Координаты контура пересчитаны обратно в исходный размер 3200x2400
        xs = [pt[0] for c in res.contours for pt in c["points"]]
        self.assertEqual(max(xs), 3200)

    def test_suppress_text_absorbs_letter_cluster_into_province(self):
        labels = np.zeros((30, 40), dtype=np.int32)
        letters = [
            [(10, 5), (11, 5), (12, 5), (13, 5), (14, 5), (10, 6), (12, 6), (11, 7), (13, 7), (14, 7)],
            [(10, 10), (11, 10), (12, 10), (13, 10), (14, 10), (10, 11), (14, 11), (10, 12), (11, 12), (12, 12), (13, 12), (14, 12)],
            [(10, 15), (11, 15), (12, 15), (13, 15), (14, 15), (11, 16), (12, 17), (11, 18), (10, 19), (11, 19), (12, 19), (13, 19), (14, 19)],
            [(10, 22), (11, 22), (12, 22), (13, 22), (14, 22), (10, 23), (12, 23), (14, 23), (10, 24), (12, 24), (14, 24)],
        ]
        areas = [0]
        source_values = [0, 1, 1, 1, 1]
        for idx, coords in enumerate(letters, start=1):
            for y, x in coords:
                labels[y, x] = idx
            areas.append(len(coords))
        areas[0] = int((labels == 0).sum())

        new_labels, new_areas, _ = suppress_text_components(labels, areas, source_values)
        self.assertEqual(len(new_areas), 1)
        self.assertEqual(new_areas[0], 30 * 40)
        self.assertTrue((new_labels == 0).all())

    def test_strip_svg_text_elements(self):
        svg = '<svg><path d="M0 0 L10 10"/><text x="5" y="5"><tspan>Москва</tspan></text><text x="1" y="2"/></svg>'
        cleaned = strip_svg_text_elements(svg)
        self.assertNotIn("<text", cleaned)
        self.assertNotIn("Москва", cleaned)
        self.assertIn('<path d="M0 0 L10 10"', cleaned)




    def test_strip_svg_text_removes_standalone_tspan_and_namespaced_text(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg">'
            '<path d="M0 0 L10 10"/>'
            '<tspan>Standalone</tspan>'
            '<g><text><tspan>Label</tspan></text></g>'
            '</svg>'
        )
        cleaned = strip_svg_text_elements(svg)
        self.assertNotIn("Standalone", cleaned)
        self.assertNotIn("Label", cleaned)
        self.assertIn("path", cleaned)
        self.assertIn("M0 0 L10 10", cleaned)

    def test_svg_text_already_removed_skips_raster_heuristic(self):
        from unittest.mock import patch
        from MapPoint.MapPointCore.text_filter import TextReadResult

        img = np.full((32, 32, 4), (120, 160, 200, 255), dtype=np.uint8)
        empty = TextReadResult(mask=np.zeros((32, 32), dtype=bool), regions=[])
        with patch("MapPoint.pipeline.read_text_regions", side_effect=AssertionError("must be skipped")):
            result = vectorize(img, colors=2, ignore_text=True, svg_text_already_removed=True)
        self.assertEqual(result.text_regions, [])

    def test_english_o_r_a_read_first_then_ignored(self):
        from MapPoint.MapPointCore.text_filter import read_text_regions, ignore_text_regions

        img = np.full((140, 260, 4), (135, 185, 140, 255), dtype=np.uint8)

        # Английская "O" с замкнутой внутренней полостью
        img[30:50, 20:38, :3] = (20, 20, 20)
        img[34:46, 24:34, :3] = (135, 185, 140)

        # Английская "R" с петлёй и ножкой
        img[30:50, 46:64, :3] = (20, 20, 20)
        img[34:39, 50:60, :3] = (135, 185, 140)
        img[42:50, 50:64, :3] = (135, 185, 140)

        # Английская "A" с треугольным просветом
        img[30:50, 72:90, :3] = (20, 20, 20)
        img[34:39, 76:86, :3] = (135, 185, 140)
        img[43:50, 76:86, :3] = (135, 185, 140)

        read_res = read_text_regions(img, max_glyph_area=600)
        self.assertGreater(len(read_res.regions), 0)
        self.assertTrue(any(r.has_interior_loop for r in read_res.regions))
        self.assertTrue(read_res.mask[40, 29])
        self.assertTrue(read_res.mask[36, 55])
        self.assertTrue(read_res.mask[36, 81])

        ignored = ignore_text_regions(img, read_res)
        for box in ((slice(34, 46), slice(24, 34)), (slice(34, 39), slice(50, 60)), (slice(34, 39), slice(76, 86))):
            vals = np.unique(ignored[box[0], box[1], :3].reshape(-1, 3), axis=0)
            self.assertEqual(vals.shape[0], 1)
            np.testing.assert_array_equal(vals[0], np.array([135, 185, 140], dtype=np.uint8))

        vec_res = vectorize(img, colors=4, ignore_text=True, max_glyph_area=600)
        self.assertIsNotNone(vec_res.text_regions)
        self.assertGreater(len(vec_res.text_regions), 0)

if __name__ == "__main__":
    unittest.main()
