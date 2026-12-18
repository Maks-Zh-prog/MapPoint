"""Python port of Vectopix src/domain/geometry/polygon.ts (jgestal/Vectopix)."""

def bezier_at(p0, p1, p2, p3, t):
    u = 1-t
    return tuple(u**3*a+3*u*u*t*b+3*u*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3))

def flatten(segments):
    loops, loop, cur = [], [], (0,0)
    for s in segments:
        p = (s['x'],s['y'])
        if s['type']=='M':
            if len(loop)>2: loops.append(loop)
            loop=[p]
        elif s['type']=='L': loop.append(p)
        elif s['type']=='C':
            c1=(s.get('cp1x',cur[0]),s.get('cp1y',cur[1]))
            c2=(s.get('cp2x',p[0]),s.get('cp2y',p[1]))
            loop.extend(bezier_at(cur,c1,c2,p,i/8) for i in range(1,9))
        cur=p
    if len(loop)>2: loops.append(loop)
    return loops

def in_polygon(p, poly):
    inside=False
    for i,a in enumerate(poly):
        b=poly[i-1]
        if (a[1]>p[1]) != (b[1]>p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:
            inside=not inside
    return inside

def bounds_of(loops):
    x0=y0=float('inf'); x1=y1=-float('inf')
    for loop in loops:
        for x,y in loop:
            x0=min(x0,x); y0=min(y0,y); x1=max(x1,x); y1=max(y1,y)
    return x0,y0,x1,y1
