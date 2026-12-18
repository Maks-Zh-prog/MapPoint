"""Merge raster regions by retracing their union, without changing source pixels."""
from .i18n import tr
from dataclasses import replace
import numpy as np
from .contour import trace_contours
from .transform import transform_point


def join_masks(first, second, ink, limit=14):
    """Fill short ink runs whose opposite ends touch different selections.

    Both passes read the original masks, so a bridge cannot propagate
    along an outer border. Non-ink pixels always interrupt a run.
    """
    joined = first | second
    if ink is None:
        return joined
    gap = ink & ~joined
    if not gap.any():
        return joined
    for a,b,g,out in ((first,second,gap,joined),(first.T,second.T,gap.T,joined.T)):
        # Pad each row separately so runs at the image edges cannot wrap.
        edges = np.diff(g.astype(np.int8),axis=1,prepend=np.int8(0),append=np.int8(0))
        y,left = np.nonzero(edges==1)
        right = np.nonzero(edges==-1)[1]
        ok = (left>0) & (right<g.shape[1]) & (right-left<=limit)
        y,left,right = y[ok],left[ok],right[ok]
        both = ((a[y,left-1] & b[y,right]) | (b[y,left-1] & a[y,right]))
        y,left,right = y[both],left[both],right[both]
        for offset in range(int((right-left).max(initial=0))):
            take = left+offset < right
            out[y[take],left[take]+offset] = True
    return joined


def merge_components(result, target, other):
    target, other = int(target), int(other)
    if target == other:
        return result
    labels = result.component_labels
    if min(target, other) < 0 or max(target, other) >= len(result.areas) or not result.areas[target] or not result.areas[other]:
        raise ValueError(tr('Выберите две существующие области'))
    transforms = dict(result.coordinate_transforms or {})
    identity = dict(dx=0., dy=0., scale=1., origin=(0., 0.))
    transform = transforms.get(target, identity)
    if transform != transforms.get(other, identity):
        raise ValueError(tr('Перед объединением отмените разные преобразования областей.'))
    ink = result.border_mask
    mask = join_masks(labels == target, labels == other,
                      None if ink is None else ink & (labels < 0))
    ys = np.flatnonzero(mask.any(axis=1))
    xs = np.flatnonzero(mask.any(axis=0))
    y0, y1, x0, x1 = ys[0], ys[-1]+1, xs[0], xs[-1]+1
    cropped = np.where(mask[y0:y1,x0:x1], target, -1)
    rings = trace_contours(cropped)
    sx = sy = 1.0 / result.scale_factor
    if getattr(result, 'image_size', None):
        sx = result.image_size[0] / labels.shape[1]
        sy = result.image_size[1] / labels.shape[0]
    for ring in rings:
        ring['points'] = [transform_point((float(x+x0)*sx,float(y+y0)*sy), **transform) for x,y in ring['points']]
        # Neighbor metadata is not valid after retracing a binary union.
        ring.pop('other_sides', None)
        ring.pop('edge_other_sides', None)
    new_labels = labels.copy()
    new_labels[mask] = target
    areas = list(result.areas)
    areas[target] = int(mask.sum())
    areas[other] = 0
    transforms.pop(other, None)
    contours = [c for c in result.contours if c['component_id'] not in (target,other)] + rings
    return replace(result, component_labels=new_labels, areas=areas, contours=contours, coordinate_transforms=transforms)
