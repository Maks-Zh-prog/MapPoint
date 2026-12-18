import unittest
import numpy as np
from MapPoint.MapPointCore.subpixel import corner_cuts, combine_axes, refine_loop, refine_open_arc

class SubpixelTests(unittest.TestCase):
    def test_combine_axes(self):
        self.assertEqual(combine_axes(.4,.2,1,1,False,False),(.2,.1))
        self.assertEqual(combine_axes(.4,.2,1,1,True,False),(0.0,.2))
    def test_corner_cut_long_runs(self):
        tx=np.array([1,1,1,1,0,0,0,0],dtype=np.int8)
        ty=np.array([0,0,0,0,1,1,1,1],dtype=np.int8)
        self.assertEqual(int(corner_cuts(tx,ty,False)[4]),1)
    def test_hard_edge_is_fixed_point(self):
        labels=np.zeros((12,12),dtype=np.int32); labels[3:9,3:9]=1
        image=np.zeros((12,12,4),dtype=np.uint8); image[:,:,3]=255; image[3:9,3:9,:3]=220
        pts=np.array([[3,3],[9,3],[9,9],[3,9]],dtype=np.int32)
        result,moved,total=refine_loop(pts,image,labels,1)
        self.assertEqual(moved,0)
        self.assertTrue(np.all(result==np.round(result)))
    def test_open_arc_endpoints_pinned(self):
        labels=np.zeros((10,12),dtype=np.int32); labels[:,:5]=1
        image=np.zeros((10,12,4),dtype=np.uint8); image[:,:,3]=255; image[:,:5,:3]=200
        pts=np.array([[5,1],[5,8]],dtype=np.int32)
        result,_,_=refine_open_arc(pts,image,labels,1)
        np.testing.assert_array_equal(result.reshape(-1,2)[[0,-1]],pts[[0,-1]])

if __name__=="__main__": unittest.main()
