"""Segment bands of ink and hatched regions in scanned maps, without OCR."""
import numpy as np
from scipy import ndimage as ndi


def mean(a, size):
    return ndi.uniform_filter(a.astype(np.float32, copy=False), size)


def expand(mask, r):
    # Explicit checks prevent scipy treating a corner as the nearest feature.
    if r <= 0 or not mask.any():
        return mask
    return ndi.distance_transform_edt(~mask) <= r


def close(mask, r):
    if not mask.any() or not r:
        return mask
    m = expand(mask, r)
    return ndi.distance_transform_edt(m) > r if not m.all() else m


def component(mask, x, y, reach):
    """Snap a click in a light gap to a nearby textured component."""
    labels, _ = ndi.label(mask)
    hit = labels[y, x]
    if not hit:
        x0, y0 = max(0, x-reach), max(0, y-reach)
        ys, xs = np.nonzero(labels[y0:y+reach+1, x0:x+reach+1])
        if not len(xs):
            return np.zeros_like(mask)
        d = (xs+x0-x)**2 + (ys+y0-y)**2
        k = d.argmin()
        if d[k] > reach**2:
            return np.zeros_like(mask)
        hit = labels[ys[k]+y0, xs[k]+x0]
    return labels == hit


def texture(ink):
    # A structure tensor estimates the local direction of the pen strokes.
    # Double angles represent undirected lines, so 1° and 179° almost agree.
    dy, dx = np.gradient(ndi.gaussian_filter(ink, .55))
    a = mean(dx*dx-dy*dy, 15)
    b = mean(2*dx*dy, 15)
    energy = mean(dx*dx+dy*dy, 15)
    strength = np.hypot(a, b)
    coherence = strength/(energy + 1e-6)
    angle = np.arctan2(-b, -a)
    # Count transitions across strokes. A single solid line is not a band.
    dark = ink > .4
    runs = np.maximum(*(mean(np.diff(dark, axis=i, prepend=False), 15)
                        for i in (0, 1))) * 7.5
    return np.cos(angle), np.sin(angle), coherence, runs


def hatch(c, s, base, x, y, gap):
    # Recover the predominant nearby hatch even if the click lands on text.
    rect = np.s_[max(0,y-18):y+19, max(0,x-18):x+19]
    u, v = (float(np.sum(d[rect]*base[rect])) for d in (c,s))
    length = np.hypot(u, v)
    if length < 4:
        return np.zeros_like(base)
    aligned = (c*u+s*v) > .65*length
    mask = mean(aligned & base, 15) > .34
    region = component(close(mask, gap), x, y, 20)
    # Enclosed letters should not punch holes through a building.
    holes, _ = ndi.label(~region)
    sizes = np.bincount(holes.ravel())
    small = sizes < min(1600, int(region.sum()*.15))
    for edge in (holes[0],holes[-1],holes[:,0],holes[:,-1]):
        small[edge] = False
    return region | small[holes]


def link_channels(mask, c, s, coherence, gap, width):
    """Continue short breaks along the stroke direction on BOTH banks of a gap.

    Cast short rays from boundary pixels. Require ink continuing behind each
    end, different components and matching local tangents. No filling along
    the sides of the strip or across an island within a single component.
    """
    if gap <= 0 or not mask.any():
        return mask
    labels, count = ndi.label(mask)
    if count < 2:
        return mask
    sizes = np.bincount(labels.ravel())
    edge = mask & ~ndi.binary_erosion(mask)
    ys,xs = np.nonzero(edge)
    valid = sizes[labels[ys,xs]] >= max(40, width*width)
    ys,xs = ys[valid],xs[valid]
    if not len(xs):
        return mask
    h,w = mask.shape
    # Orientation is unreliable in the empty part. Read it a little inside.
    depth = max(4, min(9, width//2))
    reach = min(58, 2*gap + min(gap,depth+2))
    weights = coherence * mask
    u,v = mean(c*weights, 11),mean(s*weights, 11)
    result = mask.copy()
    for i in range(16):
        angle = i*np.pi/8
        dx,dy = np.cos(angle),np.sin(angle)
        mx,my = int(round(depth*dx)),int(round(depth*dy))
        ax,ay = xs-mx,ys-my
        eligible = (ax>=0)&(ax<w)&(ay>=0)&(ay<h)
        ax,ay = ax[eligible],ay[eligible]
        x,y = xs[eligible],ys[eligible]
        origins = labels[y,x]
        ca,sa = np.cos(2*angle),np.sin(2*angle)
        def aligned(x,y):
            a,b = u[y,x],v[y,x]
            return a*ca+b*sa > np.maximum(.11,.65*np.hypot(a,b))
        ok = (labels[ay,ax]==origins)&aligned(ax,ay)
        x,y,origins = x[ok],y[ok],origins[ok]
        offsets = [(round(j*dx),round(j*dy)) for j in range(1,reach+1)]
        for j,(ox,oy) in enumerate(offsets):
            if not len(x):
                break
            xx,yy = x+ox,y+oy
            bx,by = xx+mx,yy+my
            valid = (bx>=0)&(bx<w)&(by>=0)&(by<h)&(xx>=0)&(xx<w)&(yy>=0)&(yy<h)
            x,y,origins = x[valid],y[valid],origins[valid]
            end = labels[yy[valid],xx[valid]]
            bx,by = bx[valid],by[valid]
            hit = (end!=0)&(end!=origins)&(end==labels[by,bx])&aligned(bx,by)
            hit &= sizes[end]>=max(40,width*width)
            if hit.any():
                xx,yy = x[hit],y[hit]
                for ix,iy in offsets[:j+1]:
                    result[yy+iy,xx+ix]=True
            # Stop on the first obstacle; never look through another object.
            free = end==0
            x,y,origins = x[free],y[free],origins[free]
    if np.array_equal(mask, result):
        return mask
    # Join diagonal runs at raster corners and suppress single-pixel seams.
    return ndi.binary_closing(result,structure=np.ones((3,3),bool)) | result


def fill_specks(mask, limit):
    if not limit or not mask.any():
        return mask
    holes, _ = ndi.label(~mask)
    small = np.bincount(holes.ravel()) <= limit
    small[0] = False
    for edge in (holes[0],holes[-1],holes[:,0],holes[:,-1]):
        small[edge] = False
    return mask | small[holes]


def channel(ink, c, s, coherence, runs, base, x, y, gap, width):
    # A broad field of uniform hatching usually belongs to the town.
    # A river has parallel marks locally, turning with the banks.
    u, v = mean(base*c, 85), mean(base*s, 85)
    town = np.hypot(u, v) > .38
    strokes = (coherence>.25) & (runs>1.45) & (mean(ink,15)>.14)
    band = mean(strokes,15)>.52
    # Long, straight canals can also have uniform hatching. When clicked
    # within such a patch, test for an elongated band along its ink direction.
    straight = None
    if np.hypot(u[y,x],v[y,x])>.20:
        angle = np.arctan2(v[y,x], u[y,x]) / 2
        steps = np.arange(-100,101,5)
        def extent(angle):
            iy = np.rint(y+steps*np.sin(angle)).astype(int)
            ix = np.rint(x+steps*np.cos(angle)).astype(int)
            ok = (ix>=0)&(iy>=0)&(ix<ink.shape[1])&(iy<ink.shape[0])
            return band[iy[ok],ix[ok]].sum()
        across = extent(angle+np.pi/2)
        if extent(angle) > max(28,1.4*across):
            if abs(np.sin(angle)) > .985:
                straight = 0
            elif abs(np.cos(angle)) > .985:
                straight = 1
            iy,ix = np.ogrid[:ink.shape[0],:ink.shape[1]]
            near = np.abs((ix-x)*np.sin(angle)-(iy-y)*np.cos(angle)) < 60
            aligned = u*np.cos(2*angle)+v*np.sin(2*angle) >= .28
            town &= ~(near & aligned)
    if width<=9:
        # Thin channels often consist of two bank lines and little else.
        # Count transitions within a smaller window to avoid averaging the
        # channel into the paper. Keep short bends using a softer local vote.
        dark = ink>.44
        crossings = np.maximum(*(mean(np.diff(dark, axis=i, prepend=False),11)
                                 for i in (0,1))) * 5.5
        thin = (crossings>1.24)&(mean(ink,11)>.20)&(coherence>.30)
        band |= (mean(thin,9)>.38) | (mean(ink,11)>.36)
        # Isolated trees and letters should not form a stepping stone chain.
        groups,_ = ndi.label(band)
        sizes = np.bincount(groups.ravel())
        band &= sizes[groups] >= 180
    band &= ~town
    # Reject thin spurs before bridging interrupted stretches, keeping islands.
    radius = width/2
    wide = expand(ndi.distance_transform_edt(band)>radius, radius)
    if not wide.any():
        return wide
    joined = close(wide, min(gap,5))
    if straight is not None and gap:
        # Parallel ends of a narrow straight strip have little room for a
        # circular closing element. Bridge them along the axis only.
        k = 2*gap+1
        line = ndi.maximum_filter1d(wide,k,axis=straight,mode='constant')
        joined |= ndi.minimum_filter1d(line,k,axis=straight,mode='constant')
    joined = link_channels(joined, c, s, coherence, gap, width)
    # Remove intrusions from adjacent hatch fields after gap repair.
    # Only propagate a parcel signature from a large uniform area into
    # a matching patch. Cross-bank ink should terminate that propagation.
    if straight is None and town.any():
        a,b = mean(base*c,47),mean(base*s,47)
        uniform = np.hypot(a,b)>.36
        same = (a*c+b*s)>.22
        parcel = ndi.maximum_filter(ndi.minimum_filter(town,29),81) & uniform
        trim = (mean(parcel & same,11)>.38) & (np.hypot(u,v)>.19)
        cleaned = joined & ~trim
        joined = cleaned
    selected = component(joined, x, y, max(10,gap+2))
    if width<=9 and selected.any():
        # Thin roads and text connected to a heavily engraved stream carry
        # much less ink. Prune them only if a dense core spans this reach.
        core = mean(ink,15)>.46
        if np.count_nonzero(selected & core) > .25*selected.sum():
            clean = component(selected & ndi.maximum_filter(core,19),x,y,12)
            if clean.sum()>.75*selected.sum():
                selected=clean
    return fill_specks(selected, min(gap*gap, 144))


def select_engraving(gray, alpha, px, py, mode, gap, width):
    if min(gray.shape) < 12:
        return np.zeros_like(alpha)
    ink = np.clip((220-gray.astype(np.float32))/150,0,1)
    ink[~alpha] = 0
    c,s,coherence,runs = texture(ink)
    base = (runs>1.65) & (coherence>.45)
    if mode=='hatch':
        result = hatch(c,s,base,px,py,gap)
    else:
        result = channel(ink,c,s,coherence,runs,base,px,py,gap,width)
    return component(result & alpha, px, py, max(gap+2,20))
