import numpy as np
from MapPoint.pipeline import VectorizationResult
from MapPoint.MapPointCore.contour import trace_contours
from MapPoint.MapPointCore.merge import merge_components

def test_merge_adjacent_and_island():
    labels=np.array([[0,1,-1,2],[0,1,-1,2]])
    r=VectorizationResult([],labels,[2,2,2],[],trace_contours(labels))
    m=merge_components(r,0,1)
    assert len([c for c in m.contours if c['component_id']==0])==1
    m=merge_components(m,0,2)
    assert len(m.contours)==2
    assert m.areas==[6,0,0]
    assert r.areas==[2,2,2]
