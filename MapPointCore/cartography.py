"""Protect thin ink boundaries and separate large labels from cartographic lines."""
import numpy as np
from scipy import ndimage as ndi
from bisect import bisect_left

from .text_filter import _classify_strokes


# Capture near-black antialiasing and scan noise without suppressing coloured fills.
BLACK_LIMIT = 24


def black_ink(pixels):
    return ((pixels[...,0] <= BLACK_LIMIT) & (pixels[...,1] <= BLACK_LIMIT)
            & (pixels[...,2] <= BLACK_LIMIT))


def _fine_ink(source, top, count):
    """A thin stroke is darker than *both* banks. A plain fill transition is not."""
    start = max(0, top-3)
    stripe = source[start:top+count+3]
    # Signed luminance avoids channel overflow on saturated yellow/red fills.
    lum = (stripe[:,:,0].astype(np.int16) + stripe[:,:,1].astype(np.int16)*2
           + stripe[:,:,2]) // 4
    lum[stripe[:,:,3] <= 64] = -256
    y = top - start
    mid = lum[y:y+count]
    ridges = np.zeros_like(mid, dtype=bool)
    # Opposite samples across the normal of horizontal, diagonal and vertical ink.
    for step in (1, 3):
        ridges[:,step:-step] |= (np.minimum(mid[:,:-2*step],mid[:,2*step:])
                                  - mid[:,step:-step] >= 18)
        lo, hi = max(y,step), min(y+count,len(lum)-step)
        if hi > lo:
            ridges[lo-y:hi-y] |= (np.minimum(lum[lo-step:hi-step], lum[lo+step:hi+step])
                                  - lum[lo:hi] >= 18)
    return ridges & (mid >= 0)


def _bridge_ends(ink, radius):
    """Connect nearby endpoints, including stepped diagonals, without closing whole faces."""
    if not radius or not ink.any():
        return ink
    neighbours = ndi.convolve(ink.astype(np.uint8), np.ones((3,3),np.uint8),mode='constant')
    yy,xx = np.nonzero(ink & (neighbours == 2))
    if not len(yy):
        return ink
    h,w = ink.shape
    linked = ink.copy()
    # Work in small windows around tips. A candidate across a gap must point
    # forward, not at a parallel stroke. Check both ends of a broken line.
    pad = 2*radius+1
    for y,x in zip(yy.tolist(),xx.tolist()):
        if not (0 < x < w-1 and 0 < y < h-1):
            continue
        dy,dx = np.nonzero(ink[y-1:y+2,x-1:x+2])
        vy,vx = 2-int(dy.sum()),2-int(dx.sum())
        y0,x0 = max(0,y-pad),max(0,x-pad)
        ys,xs = np.nonzero(ink[y0:y+pad+1,x0:x+pad+1])
        dy,dx = ys+y0-y,xs+x0-x
        forward = dy*vy + dx*vx
        valid = (forward>0) & (np.abs(dx*vy - dy*vx) <= forward)
        if not valid.any():
            continue
        k = np.argmin(np.where(valid, dx*dx+dy*dy, 100000))
        ay,ax = int(dy[k]),int(dx[k])
        length = max(abs(ay),abs(ax))
        for t in range(1,length):
            linked[y+round(ay*t/length),x+round(ax*t/length)] = True
    return linked


def _source_words(ink):
    """Recognize rows of separate glyphs before their projections can touch."""
    labels,n = ndi.label(ink,np.ones((3,3),bool))
    if n<3:
        return None
    h,w = ink.shape
    counts = np.bincount(labels.ravel())
    boxes = []
    for k,(rows,cols) in enumerate(ndi.find_objects(labels),1):
        a,b = rows.stop-rows.start,cols.stop-cols.start
        if not (4<=a<=70 and b<=2.25*a and counts[k]>=max(5,.12*a*b)):
            continue
        if rows.start and rows.stop<h and cols.start and cols.stop<w:
            boxes.append((cols.start,cols.stop,rows.start,rows.stop,k))
    if len(boxes)<3:
        return None
    boxes.sort()
    # Require both a common baseline and similar cap height. A short
    # segment in isolation is not evidence that a map feature is text.
    accepted = np.zeros(n+1,bool)
    for i,(left,right,top,bottom,k) in enumerate(boxes):
        size = bottom-top
        for direction in (-1,1):
            neighbours = []
            for j in range(i+direction, len(boxes) if direction>0 else -1, direction):
                x0,x1,y0,y1,other = boxes[j]
                if (x0-left)*direction > 3.3*size:
                    break
                if x0<right-1 and x1>left+1:
                    continue
                if abs(top-y0)<=.22*size and abs(bottom-y1)<=.22*size:
                    neighbours.append(other)
                    if len(neighbours)==2:
                        accepted[[k,*neighbours]]=True
                        break
    if not accepted.any():
        return None
    # Include counters and broken serifs of the same colour. Keep unrelated
    # ink (for example a line passing through a box) out of the word mask.
    found = accepted[labels]
    for left,right,top,bottom,k in boxes:
        if accepted[k]:
            patch = found[top:bottom,left:right]
            patch |= ~ink[top:bottom,left:right]
    return found


def map_lines(source, shape, ignored=(), tolerance=24, repair=1, *, fine=False, words=None):
    """Project every dark source pixel to the preview, including subpixel lines."""
    h,w = shape
    sh,sw = source.shape[:2]
    ink = np.zeros(shape,bool)
    # Work in stripes at native size, then trace connected lines on the preview.
    for top in range(0,sh,512):
        end = min(sh,top+512)
        a = source[top:end]
        rgb = a[:,:,:3]
        dark = (rgb[:,:,0]<=90) & (rgb[:,:,1]<=90) & (rgb[:,:,2]<=90) & (a[:,:,3]>64)
        if fine:
            dark |= _fine_ink(source,top,len(a))
        for color in ignored:
            d = rgb.astype(np.int16)-np.asarray(color,np.int16)
            dark &= np.einsum('ijk,ijk->ij',d,d,dtype=np.int32)>tolerance**2
        if words is not None and dark.any():
            # Overlap the stripes so a title crossing a stripe boundary
            # is still tested as a whole. Bound temporary storage on big maps.
            first,last = max(0,top-72),min(sh,end+72)
            block = source[first:last]
            # Use stronger stroke cores to separate anti-aliased neighbours.
            seeds = ((block[:,:,0] <= 125) & (block[:,:,1] <= 125)
                     & (block[:,:,2] <= 125) & (block[:,:,3]>64))
            found = _source_words(seeds) if seeds.any() else None
            if found is not None:
                padded = ndi.maximum_filter(found,3)
                # A detached nearby strong stroke may belong to a real border.
                padded &= found | ~seeds
                chars = padded[top-first:end-first]
                y,x = np.nonzero(chars)
                words[(y+top)*h//sh,x*w//sw] = True
                dark &= ~chars
        if shape==(sh,sw):
            ink[top:top+len(a)] = dark
        else:
            y,x = np.nonzero(dark)
            ink[(y+top)*h//sh,x*w//sw] = True
    if not ink.any():
        return ink
    labels,n = ndi.label(ink,np.ones((3,3),bool))
    if fine and repair:
        # Keep supported fragments even when each one alone is shorter than
        # the province threshold. Do not repair the individual dots of noise.
        counts = np.bincount(labels.ravel())
        spans = np.zeros(n+1,bool)
        for k,(rows,cols) in enumerate(ndi.find_objects(labels),1):
            dy,dx = rows.stop-rows.start, cols.stop-cols.start
            spans[k] = max(dx,dy)>=13 and counts[k] <= max(3*max(dx,dy),.25*dx*dy)
        fragments = spans[labels]
        if fragments.any():
            joined = _bridge_ends(fragments,repair)
            if not np.array_equal(fragments,joined):
                ink |= joined
                labels,n = ndi.label(ink,np.ones((3,3),bool))
    keep = np.zeros(n+1,bool)
    counts = np.bincount(labels.ravel())
    for k,(rows,cols) in enumerate(ndi.find_objects(labels),1):
        a,b = rows.stop-rows.start,cols.stop-cols.start
        span = max(a,b)
        edge = rows.start==0 or cols.start==0 or rows.stop==h or cols.stop==w
        if span<60 and not (edge and span>=min(28,min(h,w)*.65)):
            # Keep compact closed provinces as well. A large interior
            # relative to the stroke excludes most P/R counters.
            if min(a,b)<10 or counts[k]>.30*a*b:
                continue
            patch = labels[rows,cols]==k
            hole = ndi.binary_fill_holes(patch) & ~patch
            if hole.sum()<max(0.35*a*b,1.35*counts[k]):
                continue
        if min(a,b)>12 and counts[k]>.68*a*b:
            continue
        keep[k] = True
    ink = keep[labels]
    # For fine maps keep both ends of a broken line. Only join short
    # collinear gaps with ink continuing on both sides.
    if repair:
        for axis in (0,1):
            supports = ndi.minimum_filter1d(ink,5,axis=axis)
            supported = ndi.maximum_filter1d(supports,5,axis=axis)
            length = 2*repair+1
            ink |= ndi.minimum_filter1d(ndi.maximum_filter1d(supported,length,axis=axis),length,axis=axis)
    return ink


def _unprotect_letters(lines, word, regions):
    """Release character loops only within a run of aligned neighboring glyphs."""
    if not word.any() or not lines.any():
        return
    ids, _ = ndi.label(lines,np.ones((3,3),bool))
    sizes = np.bincount(ids.ravel())
    overlap = np.bincount(ids[word],minlength=len(sizes))
    h,w = lines.shape
    x_coords = [item.x0 for item in regions]
    for cid,(rows,cols) in enumerate(ndi.find_objects(ids),1):
        a,b = rows.stop-rows.start,cols.stop-cols.start
        if not (4<=a<=90 and b<=5*a and overlap[cid]>=.72*sizes[cid]):
            continue
        if not rows.start or not cols.start or rows.stop==h or cols.stop==w:
            continue
        # A long thin loop or detached province must not disappear merely
        # because a town name overlaps it.
        if sizes[cid] < .095*a*b:
            continue
        count = 0
        begin = bisect_left(x_coords,cols.start-2.6*a-95)
        for index in range(begin,len(regions)):
            other = regions[index]
            if other.x0>cols.stop+2.6*a:
                break
            if (other.x1 < cols.start-2.6*a or
                not (other.x1<=cols.start+1 or other.x0>=cols.stop-2)):
                continue
            if (.64*a<=other.y1-other.y0+1<=1.50*a and
                abs(other.y0+other.y1-rows.start-rows.stop+1)<.54*a):
                count+=1
                if count>=2:
                    lines[rows,cols][ids[rows,cols]==cid]=False
                    break


def clean_labels(pixels, detected, lines, glyph, *, fine=False):
    """Recover anti-aliased, oversized words missed by the small glyph pass."""
    rgb = pixels[:,:,:3]
    valid = pixels[:,:,3]>0
    intensity = rgb.mean(axis=2,dtype=np.float32)
    bg = ndi.uniform_filter(intensity,45)
    # Exclude straight separators before grouping nearby letters.
    horiz = ndi.minimum_filter1d(lines,51,axis=1)
    vert = ndi.minimum_filter1d(lines,51,axis=0)
    axes = ndi.maximum_filter1d(horiz,51,axis=1)|ndi.maximum_filter1d(vert,51,axis=0)
    confirmed = np.zeros_like(lines) if fine else None
    for sign in (1,-1):
        strokes = ((bg-intensity)*sign>24)&valid&~axes
        if not strokes.any():
            continue
        extra = _classify_strokes(strokes,max(2500,glyph*2),4,2,False)
        # Only accept groups with a neighbouring glyph of similar height.
        regions = [r for r in extra.regions if r.y1-r.y0>=5 and r.x1-r.x0<95]
        regions.sort(key=lambda r:r.x0)
        accepted = np.zeros_like(lines)
        for k,r in enumerate(regions):
            height = r.y1-r.y0
            for j in range(k+1,len(regions)):
                other = regions[j]
                if other.x0-r.x1>height*1.3:
                    break
                if other.x0<r.x1-2 or not .55*height<=other.y1-other.y0<=1.8*height:
                    continue
                if abs(other.y0+other.y1-r.y0-r.y1)>height*.7:
                    continue
                for box in (r,other):
                    accepted[max(0,box.y0-2):box.y1+2,max(0,box.x0-2):box.x1+2]=True
        word = extra.mask & accepted & valid
        # A printed letter can touch a long straight boundary. Detach
        # matching branches, retaining the line through the whole word.
        if not fine or sign == 1:
            detach = word & ~axes & ndi.maximum_filter(axes,81)
            if fine:
                detach &= strokes
            lines[detach] = False
        if fine:
            confirmed |= word
            if sign==1:
                _unprotect_letters(lines,word,regions)
        detected.mask |= word
    detected.mask &= ~lines
    return confirmed


def restore_background(pixels, mask, lines, *, separate=False):
    # A border itself must never be sampled as replacement paper.
    blocked = mask | lines | (pixels[:,:,3]==0)
    if not mask.any() or blocked.all():
        return pixels
    indices = ndi.distance_transform_edt(blocked,return_distances=False,return_indices=True)
    out = pixels.copy()
    y,x = np.nonzero(mask)
    by,bx = indices[0][y,x],indices[1][y,x]
    if separate and lines.any():
        # Near a bend the nearest paper may be in the next province.
        # Reject that sample instead of painting a piece of it across the line.
        faces,_ = ndi.label(~lines & (pixels[:,:,3]>0))
        same = faces[y,x] == faces[by,bx]
        y,x,by,bx = y[same],x[same],by[same],bx[same]
    out[y,x] = pixels[by,bx]
    return out
