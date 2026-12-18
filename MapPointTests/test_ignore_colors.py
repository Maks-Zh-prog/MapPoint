import numpy as np
from MapPoint.pipeline import vectorize


def test_multiple_ignored_colors_do_not_mutate_source():
    image = np.zeros((12, 12, 4), dtype=np.uint8)
    image[:, :] = (240, 240, 240, 255)
    image[2:10, 2:10] = (200, 30, 30, 255)
    image[5, :] = (0, 0, 0, 255)
    original = image.copy()
    result = vectorize(image, colors=4, tolerance=0, ignore_text=False,
                       max_dimension=100, ignore_rgb=[(0, 0, 0), (240, 240, 240)],
                       ignore_color_tolerance=1)
    assert np.array_equal(image, original)
    assert result.contours
