"""Высокоскоростной двухэтапный конвейер векторизации карт."""
from dataclasses import dataclass
import numpy as np
from PIL import Image
from .quantize import quantize_rgba
from .components import connected_components
from .contour import trace_contours
from .fit import simplify_polyline
from .cartography import black_ink, map_lines, clean_labels, restore_background
from .text_filter import (
    read_text_regions,
    ignore_text_regions,
    suppress_text_components,
    suppress_ignored_colors,
)


@dataclass
class VectorizationResult:
    palette: list
    component_labels: object
    areas: list
    source_values: list
    contours: list
    scale_factor: float = 1.0
    text_mask: object = None
    text_regions: list | None = None
    coordinate_transforms: dict | None = None
    image_size: tuple | None = None
    border_mask: object = None


def _downscale_rgba(pixels: np.ndarray, max_dimension: int) -> tuple[np.ndarray, float]:
    """Уменьшает слишком большое изображение до max_dimension по длинной стороне."""
    h, w = pixels.shape[:2]
    longest = max(w, h)
    if max_dimension <= 0 or longest <= max_dimension:
        return pixels, 1.0
    scale = max_dimension / float(longest)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    im = Image.fromarray(pixels, "RGBA").resize((new_w, new_h), Image.Resampling.NEAREST)
    return np.asarray(im, dtype=np.uint8), scale


def vectorize(
    pixels,
    colors=16,
    min_area=1,
    tolerance=0.8,
    ignore_text=True,
    max_glyph_area=240,
    max_dimension=1600,
    ignore_rgb=None,
    ignore_color_tolerance=24.0,
    svg_text_already_removed=False,
    single_letters=True,
    photo_mode=False,
    protect=True,
    repair=1,
    exclude_black=True,
):
    """Порядок обработки:
    1) Сначала читает текстовые области и петли букв (O, R, A и др.) через read_text_regions.
    2) Если ignore_text=True — игнорирует/затирает прочитанный текст через ignore_text_regions.
    3) Выполняет сегментацию и трассировку контуров без текстовых артефактов.
    """
    src = np.asarray(pixels, dtype=np.uint8)
    if src.ndim != 3 or src.shape[2] != 4 or not src.size:
        raise ValueError("Expected non-empty RGBA pixels of shape (height, width, 4)")
    orig_h, orig_w = src.shape[:2]

    work_pixels, scale = _downscale_rgba(src, max_dimension)
    scaled_glyph_area = max(12, int(round(max_glyph_area * (scale * scale))))

    alpha = work_pixels[:, :, 3].copy()
    ignored_colors = []
    if ignore_rgb is not None:
        ignored_colors = [ignore_rgb] if len(ignore_rgb)==3 and isinstance(ignore_rgb[0],(int,float)) else list(ignore_rgb)
    clean_text = ignore_text and not svg_text_already_removed
    words = np.zeros_like(alpha,bool) if clean_text and scale<1 and protect else None
    lines = (map_lines(src,alpha.shape,ignored_colors,ignore_color_tolerance,repair,
                       fine=True,words=words)
             if protect else np.zeros_like(alpha,bool))
    lines &= alpha>0
    original_black = black_ink(work_pixels) if photo_mode and exclude_black else None
    if photo_mode:
        # Smooth photographic noise on a copy only, preserving the alpha channel.
        from PIL import ImageFilter
        smooth = Image.fromarray(work_pixels[:, :, :3]).filter(ImageFilter.MedianFilter(3))
        work_pixels = work_pixels.copy()
        work_pixels[:, :, :3] = np.asarray(smooth)

    if not clean_text:
        from .text_filter import TextReadResult
        read_res = TextReadResult(
            mask=np.zeros(work_pixels.shape[:2], dtype=bool),
            regions=[],
        )
    else:
        read_res = read_text_regions(work_pixels, max_glyph_area=scaled_glyph_area,
                                     single_letters=single_letters)
    if clean_text:
        if words is not None:
            read_res.mask |= words & (alpha>0)
        confirmed = clean_labels(work_pixels,read_res,lines,scaled_glyph_area,fine=True)
    text_mask = read_res.mask
    text_regions = read_res.regions
    if photo_mode and clean_text and text_mask.any():
        # Dense texture is not a paragraph. Retain the original detail where
        # candidate strokes would erase most of the local neighbourhood.
        from scipy.ndimage import uniform_filter
        dense = uniform_filter(text_mask.astype(np.float32), size=41) > 0.62
        # Closely spaced letters can be denser than a photographic texture.
        # Keep word evidence from either resolution when smoothing a scan.
        if words is not None:
            confirmed |= words
        dense &= ~confirmed
        text_mask[dense] = False
        text_regions = [r for r in text_regions if not dense[(r.y0+r.y1)//2, (r.x0+r.x1)//2]]

    if ignore_rgb is not None:
        work_pixels = suppress_ignored_colors(work_pixels, ignored_colors, ignore_color_tolerance, scaled_glyph_area if clean_text else 0)

    if clean_text:
        work_pixels = restore_background(work_pixels, text_mask, lines, separate=exclude_black)

    if not np.array_equal(work_pixels[:, :, 3], alpha):
        work_pixels = work_pixels.copy()
        work_pixels[:, :, 3] = alpha
    # Borders remain barriers on the analysis grid, but have no component
    # or export ID. Restored lettering belongs to the underlying province.
    excluded = alpha == 0
    if exclude_black:
        excluded |= lines | black_ink(work_pixels)
        if photo_mode:
            excluded |= original_black & ~text_mask
    q = quantize_rgba(work_pixels, colors, exclude=excluded)
    if clean_text and text_mask.any() and not photo_mode:
        _merge_print_noise(q.labels, q.palette, text_mask, lines)
    if photo_mode and q.palette:
        labels = _combine_tones(q.labels, q.palette)
        q.labels = _reduce_speckles(labels, ~excluded)
    trace_ink = not exclude_black and lines.any()
    if trace_ink:
        line_index = len(q.palette)
        q.labels[alpha==0] = line_index+1
        q.labels[lines] = line_index
        q.palette.append((0,0,0))
    c = connected_components(q.labels, min_area=min_area)
    labels, areas, source_values = c.labels, c.areas, c.source_values

    if clean_text and len(areas) > 0:
        labels, areas, source_values = suppress_text_components(
            labels,
            areas,
            source_values,
            max_glyph_area=scaled_glyph_area,
        )

    if trace_ink or (clean_text and excluded.any()):
        # A second pass may absorb small separated pieces into the fill.
        # Restore the barrier and recompute connectivity before tracing.
        values = np.asarray(source_values,dtype=np.int32)[labels]
        if trace_ink:
            values[lines] = line_index
        # A tiny component can acquire the sentinel from its nearest
        # neighbour during text cleanup. Never turn it into a grey object.
        leaked = (values >= len(q.palette)) & ~excluded
        values[leaked] = q.labels[leaked]
        values[excluded] = len(q.palette)
        c = connected_components(values)
        labels,areas,source_values = c.labels,c.areas,c.source_values
    if excluded.any():
        labels[excluded] = -1
        ids, counts = np.unique(labels[labels >= 0], return_counts=True)
        remap = np.full(len(areas)+1, -1, np.int32)
        remap[ids] = np.arange(len(ids))
        labels = remap[labels]
        areas = counts.tolist()
        source_values = [source_values[i] for i in ids]
    loops = trace_contours(labels)
    sy, sx = orig_h / labels.shape[0], orig_w / labels.shape[1]

    for loop in loops:
        pts = loop["points"]
        if tolerance > 0 and len(pts) > 3:
            pts = simplify_polyline(pts, tolerance, closed=True)
        if scale != 1.0:
            pts = [
                (
                    min(orig_w, round(x * sx, 2)),
                    min(orig_h, round(y * sy, 2)),
                )
                for x, y in pts
            ]
        loop["points"] = pts

    return VectorizationResult(
        palette=q.palette,
        component_labels=labels,
        areas=areas,
        source_values=source_values,
        contours=loops,
        scale_factor=scale,
        text_mask=text_mask,
        text_regions=text_regions,
        coordinate_transforms={},
        image_size=(orig_w,orig_h),
        border_mask=excluded & (alpha > 0) if exclude_black else None,
    )


def _combine_tones(labels, palette, tolerance=20):
    """Fold similar scan tones into the commonest local palette entries."""
    if len(palette) < 2:
        return labels
    counts = np.bincount(labels.ravel(), minlength=len(palette))
    colors = np.asarray(palette, dtype=np.int32)
    # The last value is the transparency sentinel and never enters a group.
    mapping = np.arange(len(palette)+1, dtype=np.int32)
    free = np.ones(len(palette), dtype=bool)
    for cid in np.argsort(-counts[:len(palette)]):
        if not free[cid]:
            continue
        d2 = ((colors-colors[cid])**2).sum(axis=1)
        close = free & (d2 <= tolerance**2)
        mapping[np.flatnonzero(close)] = cid
        free[close] = False
    return mapping[labels]


def _reduce_speckles(labels, opaque, cutoff=24):
    """Absorb speckles in photo mode, without spreading the transparent colour."""
    from scipy.ndimage import distance_transform_edt
    groups = connected_components(labels)
    small = np.asarray(groups.areas)[groups.labels] < cutoff
    targets = small & opaque
    if not targets.any():
        return labels
    if not (opaque & ~small).any():
        # A highly textured photo can have no large flat regions at all.
        # Keep the largest available patches as seeds.
        largest = np.asarray(groups.areas)[groups.labels[opaque]].max(initial=0)
        if largest < 2:
            return labels
        small = np.asarray(groups.areas)[groups.labels] < max(2, largest//2)
        targets = small & opaque
    iy, ix = distance_transform_edt(small | ~opaque, return_distances=False,
                                    return_indices=True)
    out = labels.copy()
    out[targets] = labels[iy[targets], ix[targets]]
    return out

def _merge_print_noise(labels, palette, text, lines):
    """Absorb JPEG halos into their own paper tone, never across a border."""
    from scipy import ndimage as ndi
    if len(palette)<3:
        return
    # Beyond the printed strokes, ringing from JPEG blocks can occupy
    # several pixels. Estimate the background from flat, opaque patches,
    # never from transparent pixels or protected lines.
    nearby = ndi.maximum_filter(text,35)
    if lines.any():
        nearby |= ndi.maximum_filter(lines,33)
    clean = ~nearby & (labels < len(palette))
    uniform = ndi.minimum_filter(labels,7) == ndi.maximum_filter(labels,7)
    flat = clean & uniform
    if not flat.any():
        return
    counts = np.bincount(labels.ravel(),minlength=len(palette)+1)
    outside = np.bincount(labels[uniform],minlength=len(counts))
    noise = outside*10 <= counts
    noise[len(palette):] = False
    suspect = nearby & noise[labels] & ~lines
    if not suspect.any():
        return
    colors = np.array(palette,dtype=np.int32)
    y,x = np.nonzero(suspect)
    iy,ix = ndi.distance_transform_edt(~flat,return_distances=False,return_indices=True)
    by,bx = iy[y,x],ix[y,x]
    ref = labels[by,bx]
    diff = colors[labels[y,x]]-colors[ref]
    similar = ((diff*diff).sum(axis=1)<=22**2) & ((by-y)**2+(bx-x)**2 <= 72**2)
    if lines.any():
        # A nearby flat patch on the far side is not evidence for this face.
        faces,_ = ndi.label(~lines & (labels < len(palette)))
        similar &= faces[y,x] == faces[by,bx]
    labels[y[similar],x[similar]] = ref[similar]
