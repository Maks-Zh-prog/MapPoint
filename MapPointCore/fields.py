"""Segment bounded parcels or coherent rows on a monochrome sheet."""
import numpy as np
from scipy import ndimage as ndi

from .enclosure import contrast, barrier, consensus
from .engraving import close, component, expand, mean, texture


def field_mask(gray, alpha, px, py, gap):
    paper = np.where(alpha, gray, 255).astype(np.float32)
    empty = np.zeros_like(alpha)
    if min(gray.shape) < 12 or np.ptp(paper) < 25:
        return empty, 'rows'
    # A shared fence takes priority over direction or crop density. Avoid
    # snapping to a large neighbouring enclosure beyond the clicked parcel.
    for radius in (320, max(gray.shape)):
        top, left = max(0, py-radius), max(0, px-radius)
        crop = np.s_[top:py+radius+1, left:px+radius+1]
        x, y = px-left, py-top
        strength = contrast(paper[crop])
        region = consensus(barrier(strength, gap), x, y, minimum=2)
        if region is not None and region[max(0,y-3):y+4, max(0,x-3):x+4].any():
            out = empty.copy()
            out[crop] = expand(region, 1)
            return component(out & alpha, px, py, 4), 'fence'
        if paper[crop].shape == paper.shape:
            break

    # Without a fence, infer the row axis from repeated local marks. A
    # double angle makes opposite directions equivalent. A wider window
    # can recover the rows around a printed name on a blank patch.
    low, high = np.percentile(paper[::2,::2], (.5, 96))
    ink = np.clip((high-paper)/max(55, high-low), 0, 1).astype('f')
    c, s, q, runs = texture(ink)
    marks = (runs > 1.18) & (q > .38)
    for radius in (14, 30, 52):
        box = np.s_[max(0,py-radius):py+radius+1, max(0,px-radius):px+radius+1]
        weights = marks[box]*q[box]
        u, v = (np.sum(d[box]*weights) for d in (c,s))
        length = np.hypot(u,v)
        if length > max(45, .35*weights.sum()):
            break
    else:
        return empty, 'rows'
    agree = (c*u+s*v) > .72*length
    dense = mean(marks & agree, 13) > .39
    # Remove thin connections through lettering before repairing seams.
    cores = ndi.distance_transform_edt(dense) > 5
    rows = expand(cores, 5) & dense
    rows = close(rows, min(gap, 4))
    selected = component(ndi.binary_fill_holes(rows) & alpha, px, py, 7)
    if selected.sum() < 140:
        return empty, 'rows'
    return selected, 'rows'
