import numpy as np
from MapPoint.MapPointCore.text_filter import suppress_ignored_colors

def test_p_counter_and_large_border():
    im = np.full((80,100,4), (100,180,120,255), dtype=np.uint8)
    im[5:20,5:15,:3] = 0
    im[7:12,7:13,:3] = 255
    im[15:20,7:15,:3] = (100,180,120)
    im[30:70,30:90,:3] = 0
    im[32:68,32:88,:3] = (180,100,100)
    original = im.copy()
    out = suppress_ignored_colors(im, [(0,0,0)], 0, 240)
    assert np.all(out[7:12,7:13,:3] == (100,180,120))
    assert np.all(out[40:60,40:80,:3] == (180,100,100))
    assert np.array_equal(im, original)

def test_counter_fill_disabled():
    im = np.full((20,20,4), 255, dtype=np.uint8)
    im[3:12,3:12,:3] = 0
    im[5:10,5:10,:3] = (100,120,140)
    out = suppress_ignored_colors(im, [(0,0,0)], 0, 0)
    assert np.array_equal(out[5:10,5:10], im[5:10,5:10])
