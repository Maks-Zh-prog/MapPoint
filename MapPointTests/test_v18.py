import numpy as np
from MapPoint.MapPointCore.contour import trace_contours
from MapPoint.MapPointCore.fit import simplify_polyline
from MapPoint.MapPointCore.merge import merge_components
from MapPoint.pipeline import VectorizationResult
from MapPoint.MapPointExport.html_export import export_html

def test_small_closed_ring_survives():
    assert len(simplify_polyline([(0,0),(1,0),(1,1),(0,1)],100,True)) >= 3

def test_merge_hole_and_html(tmp_path):
    a=np.array([[0,1,0,-1,2],[0,-1,0,-1,2],[0,0,0,-1,2]])
    r=VectorizationResult([(12,34,56)],a,[7,1,3],[0,0,0],trace_contours(a))
    r=merge_components(merge_components(r,0,1),0,2)
    assert len(r.contours)==3
    assert sum(c['is_hole'] for c in r.contours)==1
    p=tmp_path/'map.html'; export_html(r,p,5,3)
    s=p.read_text(); assert s.count('<path data-id=')==1 and '"isHole": true' in s and 'fill-rule="evenodd"' in s
