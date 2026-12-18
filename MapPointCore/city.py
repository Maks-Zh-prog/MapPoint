"""Find a settlement by its enclosing ink outline, independent of hatch angle."""
import numpy as np
from scipy import ndimage as ndi

from .engraving import close, expand, mean
from .enclosure import stable_outline


def _forts(gray,room):
    """Look for compact cross-hatched annexes with many small white cells."""
    ink = gray < 180
    labels,n = ndi.label(~ink)
    count = np.bincount(labels.ravel())
    cells = (count[labels]<=85)&(count[labels]>=3)&(labels>0)
    grid = np.zeros(n+1,bool)
    for k,box in enumerate(ndi.find_objects(labels),1):
        if 3<=count[k]<=85:
            dy,dx = (sl.stop-sl.start for sl in box)
            grid[k] = max(dx,dy)<=13 and max(dx,dy)<min(dx,dy)*2.1
    bulk = mean(grid[labels],21)>.115
    cores = ndi.distance_transform_edt(close(bulk,3))>13
    if not cores.any():
        return room
    # Recover the outer line and small projections, but not thin roads.
    solid = close(ink|cells,2)
    patch = expand(ndi.distance_transform_edt(solid)>5,5)
    patch &= ndi.maximum_filter(bulk,55) & ndi.maximum_filter(cores,91)
    groups,_ = ndi.label(patch)
    contact = expand(room,5)
    result = room.copy()
    for k in np.unique(groups[contact]):
        if k == 0:
            continue
        part = groups==k
        if (part & contact).sum()<32 or (part & ~room).sum()<140:
            continue
        if (part & bulk & ~room).sum()<180:
            continue
        result |= part
    return result


def _open_outline(gray,x,y,gap):
    """Unclosed walls: group a field of strokes without following any one line."""
    ink = gray < 170
    edges = np.maximum(*(mean(np.diff(ink,axis=i,prepend=False),17) for i in (0,1)))
    field = (edges>.16)&(mean(ink,17)>.12)
    full = close(field,min(gap,9))
    dist = ndi.distance_transform_edt(full)
    yy,xx=np.ogrid[:gray.shape[0],:gray.shape[1]]
    for r in (16,8,3):
        cores,_ = ndi.label(dist>r)
        nearby = (xx-x)**2+(yy-y)**2 <= (r+8)**2
        values = np.unique(cores[nearby])
        if not values.any():
            continue
        sizes = np.bincount(cores.ravel())
        label = max(values[values>0],key=lambda k:sizes[k])
        return ndi.binary_fill_holes(expand(cores==label,r) & full)
    return np.zeros_like(ink)


def city_mask(gray, alpha, px, py, gap, annex=True):
    # Work locally at first, then enlarge the window for big or off-centre
    # settlements. Never use a crop edge as a fictional wall.
    h,w = gray.shape
    blank = np.zeros_like(alpha)
    for radius in (336, 672, max(h,w)):
        top,left = max(0,py-radius),max(0,px-radius)
        crop = np.s_[top:py+radius+1,left:px+radius+1]
        a = gray[crop].copy()
        a[~alpha[crop]] = 255
        x,y = px-left,py-top
        room = stable_outline(a,x,y,gap)
        if room is not None or a.shape==gray.shape:
            break
    if room is None:
        room = _open_outline(a,x,y,gap)
        how = 'texture'
    else:
        room = expand(room,1.5)
        if annex:
            room = _forts(a,room)
        how = 'walls'
    result = blank
    if room[max(0,y-7):y+8,max(0,x-7):x+8].any():
        merged = close(room,min(5,gap)) if gap else room
        result[crop] = ndi.binary_fill_holes(merged)
    return result & alpha,how
