from MapPoint.MapPointCore.polygon import bezier_at, flatten, in_polygon, bounds_of

def test_geometry():
    assert bezier_at((0,0),(0,0),(8,8),(8,8),.5)==(4,4)
    poly=[(0,0),(10,0),(10,10),(0,10)]
    assert in_polygon((5,5),poly)
    assert not in_polygon((11,5),poly)
    assert bounds_of([poly])==(0,0,10,10)
    assert len(flatten([{'type':'M','x':0,'y':0},{'type':'C','x':8,'y':8}])[0])==9
