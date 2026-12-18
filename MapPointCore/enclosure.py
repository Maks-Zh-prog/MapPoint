"""Find an outline that encloses the click and persists across contrast levels."""
import numpy as np
from scipy import ndimage as ndi


def contrast(gray):
    # Contrast on this sheet, including faded copies and grey paper.
    low, high = np.percentile(gray[::2,::2], (.7,96))
    if high-low < 35:
        low, high = float(gray.min()), float(gray.max())
    ink = np.clip((high-gray.astype(np.float32))/max(high-low, 32),0,1)
    return ndi.gaussian_filter(ink,.85)


def barrier(strength, gap):
    if gap:
        # A break can be repaired only if there are lines on BOTH sides.
        # Look along each axis independently to avoid painting over corners.
        n = 2*max(1,(gap+1)//2)+1
        bridge = np.zeros_like(strength)
        for axis in (0,1):
            line = ndi.maximum_filter1d(strength,n,axis=axis)
            np.maximum(bridge,ndi.minimum_filter1d(line,n,axis=axis),out=bridge)
        strength = np.maximum(strength,bridge*.92)
    return strength


def enclosed(strength, level, x, y):
    """Exclude everything connected to the outside of this window."""
    open_space = strength < level
    labels,n = ndi.label(open_space)
    area = np.bincount(labels.ravel(),minlength=n+1)
    area[0] = 0
    for edge in (labels[:,0],labels[:,-1],labels[0],labels[-1]):
        area[edge] = 0
    # Snap a click on a letter or a dense attached tower to open interior.
    r = 84
    j0,i0 = max(y-r,0),max(x-r,0)
    local=labels[j0:y+r+1,i0:x+r+1]
    yy,xx=np.ogrid[j0:j0+local.shape[0],i0:i0+local.shape[1]]
    dist=np.full(n+1,np.inf)
    np.minimum.at(dist,local,(xx-x)**2+(yy-y)**2)
    order = np.flatnonzero((area>=95) & (dist<np.maximum(64,area*.24)))
    if not len(order):
        return None
    ids=order[np.argsort(-area[order]/(1+dist[order]/360))]
    for k in ids[:3]:
        mask=labels==k
        rows=np.flatnonzero(mask.any(axis=1))
        cols=np.flatnonzero(mask.any(axis=0))
        box=np.s_[rows[0]:rows[-1]+1, cols[0]:cols[-1]+1]
        cut=mask[box]
        if min(cut.shape)<9 or area[k]<.25*cut.size:
            continue
        shape=ndi.binary_fill_holes(cut)
        if ndi.distance_transform_edt(np.pad(shape,1)).max()<max(4,.05*max(shape.shape)):
            continue
        mask[box]=shape
        return mask
    return None


def stable_outline(gray,x,y,gap):
    """Use a consensus of overlapping outlines. Isolated strokes have no vote."""
    strength=contrast(gray)
    if strength.max() < .41:
        return None
    # Prefer the smallest repair that holds at multiple contrast levels.
    # A broad closing can seal the mouth of a narrow bastion from inside.
    if gap>4:
        fine = consensus(barrier(strength,4),x,y,minimum=3)
        if fine is not None:
            return fine
    return consensus(barrier(strength,gap),x,y,minimum=1)


def consensus(strength,x,y,minimum):
    levels=(.72,.66,.61,.56,.51,.46,.41)
    candidates=[]
    for level in levels:
        inside=enclosed(strength,level,x,y)
        if inside is None:
            continue
        area=int(inside.sum())
        fringe=ndi.binary_dilation(inside) & ~inside
        # The actual boundary should pass through ink for most of its length.
        edge_score=float(strength[fringe].mean())
        if area<95 or area>strength.size*.9 or edge_score<.36:
            continue
        candidates.append((inside,area,edge_score))
    if not candidates:
        return None
    scores=[]
    for i,(m,a,q) in enumerate(candidates):
        score=0
        votes=0
        for other,b,_ in candidates:
            if min(a,b)<.70*max(a,b):
                continue
            intersection=np.count_nonzero(m&other)
            overlap=intersection/(a+b-intersection)
            if overlap>.70:
                score+=overlap
                votes+=1
        scores.append(score*q**.4*a**.32 if votes>=minimum else 0)
    if not max(scores):
        return None
    return candidates[np.argmax(scores)][0]
