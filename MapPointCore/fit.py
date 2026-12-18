"""Упрощение полилиний методом Ramer–Douglas–Peucker."""
import math

def _distance_to_segment(p, a, b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    if dx==0 and dy==0: return math.hypot(p[0]-a[0],p[1]-a[1])
    t=max(0.0,min(1.0,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(p[0]-(a[0]+t*dx),p[1]-(a[1]+t*dy))

def simplify_polyline(points, tolerance=1.0, closed=False):
    """Уменьшает число вершин, сохраняя отклонение примерно в пределах tolerance."""
    pts=list(points)
    if len(pts)<=2 or tolerance<=0: return pts
    if closed and pts[0]!=pts[-1]: pts.append(pts[0])
    keep={0,len(pts)-1}; stack=[(0,len(pts)-1)]
    while stack:
        first,last=stack.pop()
        if last-first<=1: continue
        d,idx=max((_distance_to_segment(pts[i],pts[first],pts[last]),i) for i in range(first+1,last))
        if d>tolerance:
            keep.add(idx); stack.extend(((first,idx),(idx,last)))
    out=[pts[i] for i in sorted(keep)]
    if closed and len(out)>1 and out[-1]==out[0]: out.pop()
    if closed and len(out)<3:
        return pts[:-1]
    return out
