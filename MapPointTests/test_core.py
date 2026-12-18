import unittest
import numpy as np
from MapPoint.MapPointCore.components import connected_components
from MapPoint.MapPointCore.contour import trace_contours
from MapPoint.MapPointCore.fit import simplify_polyline

class CoreTests(unittest.TestCase):
    def test_components(self):
        a=np.array([[1,1,0],[1,0,0]],dtype=np.int32)
        c=connected_components(a)
        self.assertEqual(len(c.areas),2)
        self.assertEqual(sorted(c.areas),[3,3])
    def test_contour_square(self):
        a=np.zeros((2,2),dtype=np.int32)
        loops=trace_contours(a)
        self.assertEqual(len(loops),1)
        self.assertEqual(len(loops[0]["points"]),4)
    def test_simplify(self):
        pts=[(0,0),(1,0.1),(2,0),(2,2)]
        out=simplify_polyline(pts,0.2)
        self.assertLessEqual(len(out),4)

if __name__=="__main__": unittest.main()
