import numpy as np
from MapPoint.MapPointCore.text_filter import suppress_ignored_colors

def test_large_counter_with_small_gap():
    im = np.full((90,100,4), (100,180,120,255), dtype=np.uint8)
    im[10:40,10:35,:3] = 0
    im[14:36,14:31,:3] = 255
    im[10:14,22,:3] = (100,180,120)
    out = suppress_ignored_colors(im, [(0,0,0)], 0, 240)
    assert np.all(out[14:36,14:31,:3] == (100,180,120))

def test_color_distance_no_overflow():
    im = np.full((12,12,4),255,dtype=np.uint8)
    im[4,4,:3] = 0
    out = suppress_ignored_colors(im, [(0,0,0)], 0, 0)
    assert np.all(out == 255)
