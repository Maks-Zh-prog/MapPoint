"""Двухэтапный модуль: сначала чтение текстовых областей (включая петли букв O, R, A и др.),
затем их игнорирование/закрашивание до квантования и выделения контуров.
"""
from collections import deque
from dataclasses import dataclass
import numpy as np

try:
    from scipy.ndimage import (
        label as _scipy_label,
        find_objects as _scipy_find_objects,
        uniform_filter as _scipy_uniform_filter,
        binary_dilation as _scipy_dilation,
        binary_closing as _scipy_closing,
        binary_fill_holes as _scipy_fill_holes,
        distance_transform_edt as _scipy_edt,
    )
    _HAS_SCIPY = True
except ImportError:
    _HAS_SCIPY = False


@dataclass
class DetectedTextRegion:
    """Прочитанный фрагмент текста / глиф с границами и признаком внутренней петли."""
    x0: int
    y0: int
    x1: int
    y1: int
    area: int
    has_interior_loop: bool


@dataclass
class TextReadResult:
    """Результат шага «прочитать текст» до этапа игнорирования."""
    mask: np.ndarray
    regions: list[DetectedTextRegion]


def _box_mean_2d(arr: np.ndarray, radius: int) -> np.ndarray:
    """Быстрое скользящее среднее по окну (2*radius+1)x(2*radius+1)."""
    if _HAS_SCIPY:
        return _scipy_uniform_filter(arr, size=2 * radius + 1, mode="nearest")
    h, w = arr.shape
    r = max(1, int(radius))
    padded = np.pad(arr, ((r + 1, r), (r + 1, r)), mode="edge")
    ii = padded.cumsum(axis=0).cumsum(axis=1)
    total = (
        ii[2 * r + 1 : 2 * r + 1 + h, 2 * r + 1 : 2 * r + 1 + w]
        - ii[:h, 2 * r + 1 : 2 * r + 1 + w]
        - ii[2 * r + 1 : 2 * r + 1 + h, :w]
        + ii[:h, :w]
    )
    return total / float((2 * r + 1) ** 2)


def _label_binary_8(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """8-связная маркировка бинарной маски."""
    if _HAS_SCIPY:
        struct8 = np.ones((3, 3), dtype=np.int32)
        lbl, n = _scipy_label(mask, structure=struct8)
        return lbl.astype(np.int32, copy=False), int(n)
    h, w = mask.shape
    comp = np.zeros((h, w), dtype=np.int32)
    ys, xs = np.nonzero(mask)
    cid = 0
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if comp[y0, x0] != 0:
            continue
        cid += 1
        comp[y0, x0] = cid
        stack = [(y0, x0)]
        while stack:
            cy, cx = stack.pop()
            for ny in range(max(0, cy - 1), min(h, cy + 2)):
                for nx in range(max(0, cx - 1), min(w, cx + 2)):
                    if mask[ny, nx] and comp[ny, nx] == 0:
                        comp[ny, nx] = cid
                        stack.append((ny, nx))
    return comp, cid


def _fill_glyph_loops_and_regions(
    comp_map: np.ndarray,
    accepted_ids: np.ndarray,
    counts: np.ndarray,
    min_x: np.ndarray,
    max_x: np.ndarray,
    min_y: np.ndarray,
    max_y: np.ndarray,
    max_hole_area: int = 400,
) -> tuple[np.ndarray, list[DetectedTextRegion]]:
    """Читает каждый принятый глиф и закрывает внутренние петли (O, R, A, D, Q, B, P),
    формируя список прочитанных областей и маску внутренних полостей.
    """
    h, w = comp_map.shape
    holes_mask = np.zeros((h, w), dtype=bool)
    regions: list[DetectedTextRegion] = []
    if accepted_ids.size == 0:
        return holes_mask, regions

    for cid in accepted_ids.tolist():
        gx0, gx1 = int(min_x[cid]), int(max_x[cid])
        gy0, gy1 = int(min_y[cid]), int(max_y[cid])
        area_val = int(counts[cid])
        x0 = max(0, gx0 - 1)
        x1 = min(w, gx1 + 2)
        y0 = max(0, gy0 - 1)
        y1 = min(h, gy1 + 2)
        bw = x1 - x0
        bh = y1 - y0
        has_loop = False

        if _HAS_SCIPY and bw >= 5 and bh >= 5 and (bw * bh) <= max(2000, max_hole_area * 16):
            sub = comp_map[y0:y1, x0:x1] == cid
            filled = _scipy_fill_holes(sub)
            closed = _scipy_closing(np.pad(sub, 2), structure=np.ones((3,3), bool))[2:-2,2:-2]
            sealed = _scipy_fill_holes(sub | closed)
            holes = (filled & ~sub) | (sealed & ~closed)
            if holes.any():
                h_map, n_h = _scipy_label(holes)
                if n_h > 0:
                    h_counts = np.bincount(h_map.ravel(), minlength=n_h + 1)
                    for hk in range(1, n_h + 1):
                        if int(h_counts[hk]) <= max_hole_area:
                            holes_mask[y0:y1, x0:x1][h_map == hk] = True
                            has_loop = True

        regions.append(
            DetectedTextRegion(
                x0=gx0,
                y0=gy0,
                x1=gx1,
                y1=gy1,
                area=area_val,
                has_interior_loop=has_loop,
            )
        )

    return holes_mask, regions


def _propagate_local_background(cleaned: np.ndarray, mask: np.ndarray, max_iters: int = 64) -> np.ndarray:
    """Заполняет замаскированные пиксели ближайшим открытым фоном:
    при наличии SciPy использует distance_transform_edt (O(N), без ограничений по ширине буквы),
    иначе — векторное распространение по соседям.
    """
    if not mask.any() or mask.all():
        return cleaned
    m = np.asarray(mask, dtype=bool)
    if _HAS_SCIPY:
        nearest_y, nearest_x = _scipy_edt(m, return_distances=False, return_indices=True)
        cleaned[m] = cleaned[nearest_y[m], nearest_x[m]]
        return cleaned

    unresolved = m.copy()
    h, w = unresolved.shape
    for _ in range(max_iters):
        if not unresolved.any():
            break
        progressed = False
        if h > 1:
            dst = unresolved[1:, :] & (~unresolved[:-1, :])
            if dst.any():
                cleaned[1:, :][dst] = cleaned[:-1, :][dst]
                unresolved[1:, :][dst] = False
                progressed = True
            dst = unresolved[:-1, :] & (~unresolved[1:, :])
            if dst.any():
                cleaned[:-1, :][dst] = cleaned[1:, :][dst]
                unresolved[:-1, :][dst] = False
                progressed = True
        if w > 1:
            dst = unresolved[:, 1:] & (~unresolved[:, :-1])
            if dst.any():
                cleaned[:, 1:][dst] = cleaned[:, :-1][dst]
                unresolved[:, 1:][dst] = False
                progressed = True
            dst = unresolved[:, :-1] & (~unresolved[:, 1:])
            if dst.any():
                cleaned[:, :-1][dst] = cleaned[:, 1:][dst]
                unresolved[:, :-1][dst] = False
                progressed = True
        if not progressed:
            break
    return cleaned


def read_text_regions(
    pixels: np.ndarray,
    max_glyph_area: int = 240,
    min_glyph_area: int = 3,
    contrast_threshold: float = 28.0,
    min_cluster_size: int = 2,
    single_letters: bool = True,
) -> TextReadResult:
    """Шаг 1 («прочитать текст»): находит текстовые символы и их внутренние петли
    (включая английские O, R, A и др.), формируя список прочитанных областей и маску.
    """
    rgba = np.asarray(pixels)
    if rgba.ndim != 3 or rgba.shape[2] < 3:
        raise ValueError("Expected HxWx3 or HxWx4 image")
    h, w = rgba.shape[:2]
    if h < 8 or w < 8:
        return TextReadResult(mask=np.zeros((h, w), dtype=bool), regions=[])

    rgb = rgba[:, :, :3].astype(np.float32)
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    effective_max_area = max(int(max_glyph_area), 320) if max_glyph_area >= 180 else int(max_glyph_area)
    est_glyph_h = max(10, min(42, int(np.sqrt(max(16, effective_max_area)) * 1.6)))
    local_bg = _box_mean_2d(luma, est_glyph_h)

    dark_diff = local_bg - luma
    light_diff = luma - local_bg

    # Label the two polarities separately. A white counter surrounded by
    # black ink must not be joined to the stem before testing its topology.
    mask = np.zeros((h, w), dtype=bool)
    regions = []
    valid = rgba[:, :, 3] > 32 if rgba.shape[2] == 4 else None
    for diff in (dark_diff, light_diff):
        strokes = diff > contrast_threshold
        if valid is not None:
            strokes &= valid
        part = _classify_strokes(strokes, effective_max_area, min_glyph_area,
                                 min_cluster_size, single_letters)
        mask |= part.mask
        regions.extend(part.regions)
    if valid is not None:
        mask &= valid
    return TextReadResult(mask, regions)


def _letter_shape(sub, closing=False):
    """Check isolated capitals without relying on a particular installed font."""
    h, w = sub.shape
    if h < 5 or w > 1.15 * h:
        return False
    # Narrow upright I or italic stroke. Require ink on every row.
    rows = sub.sum(axis=1)
    if w <= 0.34*h and rows.max() <= max(2, 0.34*h) and rows.min():
        return True
    if w <= .55*h and rows.max() <= max(2, .34*h) and rows.min():
        centers = (sub.argmax(axis=1) + w-1 - sub[:, ::-1].argmax(axis=1))/2
        if np.max(np.abs(centers-np.linspace(centers[0], centers[-1], h))) <= 1:
            return True
    if w < 3 or w > 1.15*h:
        return False
    left = sub.argmax(axis=1)
    right = w - sub[:, ::-1].argmax(axis=1)
    spans = right-left
    mid = slice(h//4, max(h//4+1, 3*h//4))
    # Serif I and L have a narrow middle stem and a wide foot.
    if (spans[mid].mean() <= w*.66 and spans[-max(2,h//4):].max() >= w*.82
            and rows[-max(2,h//4):].max() >= w*.58):
        if left[mid].mean() <= w*.39 or spans[:max(2,h//4)].max() >= w*.75:
            return True
    if not _HAS_SCIPY or w < 4:
        return False
    # An upper bowl with a stem continuing below it distinguishes P/R
    # from a rectangular border. Bridge one-pixel breaks in the bowl.
    padded = np.pad(sub, 2)
    if closing:
        padded |= _scipy_closing(padded, structure=np.ones((3,3), bool))
    holes = (_scipy_fill_holes(padded) & ~padded)[2:-2,2:-2]
    if not holes.any():
        return False
    y = np.nonzero(holes)[0]
    return (y.max() < .72*h and y.mean() < .48*h and
            left[-max(2,h//4):].mean() < .40*w and
            rows[-max(2,h//4):].min() < w*.80)


def _joined_letters(sub):
    """Touching serifs can connect several glyphs into one component."""
    if not _HAS_SCIPY:
        return False
    h, w = sub.shape
    if h < 6 or not 1.15*h < w <= 5*h or sub.mean() > .78:
        return False
    # Look for several separated stems, plus a small enclosed upper bowl.
    row = sub[max(1,h//4)]
    if np.count_nonzero(row & ~np.r_[False,row[:-1]]) < 3:
        return False
    holes = _scipy_fill_holes(sub) & ~sub
    return holes[:h//2].any() and not holes[round(.72*h):].any()


def _classify_strokes(raw_strokes, effective_max_area, min_glyph_area,
                      min_cluster_size, single_letters):
    h, w = raw_strokes.shape
    if not raw_strokes.any():
        return TextReadResult(mask=np.zeros((h, w), dtype=bool), regions=[])

    comp_map, n_comp = _label_binary_8(raw_strokes)
    if n_comp == 0:
        return TextReadResult(mask=np.zeros((h, w), dtype=bool), regions=[])

    counts = np.bincount(comp_map.ravel(), minlength=n_comp + 1)
    yy, xx = np.nonzero(comp_map > 0)
    cids = comp_map[yy, xx]
    min_x = np.full(n_comp + 1, w, dtype=np.int32)
    max_x = np.full(n_comp + 1, -1, dtype=np.int32)
    min_y = np.full(n_comp + 1, h, dtype=np.int32)
    max_y = np.full(n_comp + 1, -1, dtype=np.int32)

    np.minimum.at(min_x, cids, xx)
    np.maximum.at(max_x, cids, xx)
    np.minimum.at(min_y, cids, yy)
    np.maximum.at(max_y, cids, yy)

    bw = np.maximum(1, max_x - min_x + 1)
    bh = np.maximum(1, max_y - min_y + 1)
    bbox_area = np.maximum(1, bw * bh).astype(np.float32)
    fill_ratio = counts.astype(np.float32) / bbox_area
    aspect = np.maximum(
        bw.astype(np.float32) / np.maximum(1, bh).astype(np.float32),
        bh.astype(np.float32) / np.maximum(1, bw).astype(np.float32),
    )

    max_dim = max(48, int(np.sqrt(effective_max_area) * 3.5))
    # Limit the length of I-shaped candidates and exclude the image frame.
    inside = (min_x > 0) & (min_y > 0) & (max_x < w-1) & (max_y < h-1)
    narrow = (bw <= .34*bh) & (bh >= 5)
    limit = max(10, int(np.sqrt(effective_max_area)*2.65))
    idx_range = np.arange(1, n_comp + 1)
    valid = (
        (counts[1:] >= min_glyph_area)
        & inside[1:]
        & ((counts[1:] <= effective_max_area) |
           ((counts[1:] <= effective_max_area*4) & (bh[1:] <= limit) & (bw[1:] <= bh[1:]*5)))
        & (bw[1:] <= max_dim)
        & (bh[1:] <= max_dim)
        & (((aspect[1:] <= 7.5) & (fill_ratio[1:] <= 0.92)) |
           (narrow[1:] & (bh[1:] <= limit)))
        & (fill_ratio[1:] >= 0.02)
    )
    cand_arr = idx_range[valid]
    # Oversize components need a letter-like structure even near another mark.
    keep = []
    joined = set()
    for cid in cand_arr:
        if bw[cid] > bh[cid]*1.15 or counts[cid] > effective_max_area:
            sub = comp_map[min_y[cid]:max_y[cid]+1, min_x[cid]:max_x[cid]+1] == cid
            if _joined_letters(sub):
                joined.add(cid)
            elif counts[cid] > effective_max_area and not _letter_shape(sub):
                continue
        keep.append(cid)
    cand_arr = np.asarray(keep, dtype=np.intp)
    if cand_arr.size == 0:
        return TextReadResult(mask=np.zeros((h, w), dtype=bool), regions=[])

    cx = 0.5 * (min_x[cand_arr] + max_x[cand_arr]).astype(np.float32)
    cy = 0.5 * (min_y[cand_arr] + max_y[cand_arr]).astype(np.float32)
    g_size = np.maximum(bh[cand_arr].astype(np.float32), bw[cand_arr].astype(np.float32))

    n_cand = cand_arr.size
    adj = [[] for _ in range(n_cand)]
    cell_size = max(28.0, float(np.percentile(g_size, 90)) * 3.0)
    grid: dict[tuple[int, int], list[int]] = {}
    gx_arr = np.floor(cx / cell_size).astype(np.int32)
    gy_arr = np.floor(cy / cell_size).astype(np.int32)
    for idx in range(n_cand):
        grid.setdefault((int(gx_arr[idx]), int(gy_arr[idx])), []).append(idx)

    # With a minimum cluster size of two, just one neighbour is enough.
    # Do not build a dense graph on grainy scans.
    pairs_only = min_cluster_size == 2
    for i in range(n_cand):
        if pairs_only and adj[i]:
            continue
        gx, gy = int(gx_arr[i]), int(gy_arr[i])
        s1 = float(g_size[i])
        x1, y1 = float(cx[i]), float(cy[i])
        for ny in (gy, gy - 1, gy + 1):
            if pairs_only and adj[i]:
                break
            for nx in (gx, gx - 1, gx + 1):
                if pairs_only and adj[i]:
                    break
                bucket = grid.get((nx, ny))
                if not bucket:
                    continue
                for j in bucket:
                    if j == i or (not pairs_only and j < i):
                        continue
                    s2 = float(g_size[j])
                    if max(s1, s2) / max(1.0, min(s1, s2)) > 2.8:
                        continue
                    dist = float(np.hypot(x1 - float(cx[j]), y1 - float(cy[j])))
                    if dist <= max(20.0, 3.0 * max(s1, s2)):
                        adj[i].append(j)
                        adj[j].append(i)
                        if pairs_only:
                            break

    visited = np.zeros(n_cand, dtype=bool)
    accepted_comp_ids = []
    for i in range(n_cand):
        if visited[i]:
            continue
        cluster = []
        q = deque([i])
        visited[i] = True
        while q:
            u = q.popleft()
            cluster.append(u)
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)

        if len(cluster) >= min_cluster_size:
            for u in cluster:
                accepted_comp_ids.append(int(cand_arr[u]))
        elif len(cluster) == 1:
            cid = int(cand_arr[cluster[0]])
            sub = comp_map[min_y[cid]:max_y[cid]+1, min_x[cid]:max_x[cid]+1] == cid
            if (cid in joined or (counts[cid] <= 18 and fill_ratio[cid] < 0.78) or
                    (single_letters and bh[cid] <= limit and
                     (_letter_shape(sub) or _letter_shape(sub, closing=True)))):
                accepted_comp_ids.append(cid)

    if not accepted_comp_ids:
        return TextReadResult(mask=np.zeros((h, w), dtype=bool), regions=[])

    acc_arr = np.asarray(accepted_comp_ids, dtype=np.intp)
    keep_lookup = np.zeros(n_comp + 1, dtype=bool)
    keep_lookup[acc_arr] = True
    text_mask = keep_lookup[comp_map]

    holes_mask, regions = _fill_glyph_loops_and_regions(
        comp_map=comp_map,
        accepted_ids=acc_arr,
        counts=counts,
        min_x=min_x,
        max_x=max_x,
        min_y=min_y,
        max_y=max_y,
        max_hole_area=max(120, effective_max_area * 2),
    )
    if holes_mask.any():
        text_mask |= holes_mask

    if _HAS_SCIPY:
        dilated = _scipy_dilation(text_mask, structure=np.ones((3, 3), dtype=bool))
    else:
        dilated = text_mask.copy()
        dilated[1:, :] |= text_mask[:-1, :]
        dilated[:-1, :] |= text_mask[1:, :]
        dilated[:, 1:] |= text_mask[:, :-1]
        dilated[:, :-1] |= text_mask[:, 1:]

    return TextReadResult(mask=dilated, regions=regions)


def detect_text_mask_from_image(
    pixels: np.ndarray,
    max_glyph_area: int = 240,
    min_glyph_area: int = 3,
    contrast_threshold: float = 28.0,
    min_cluster_size: int = 2,
) -> np.ndarray:
    """Возвращает бинарную маску прочитанного текста (включая внутренние петли O, R, A)."""
    return read_text_regions(
        pixels=pixels,
        max_glyph_area=max_glyph_area,
        min_glyph_area=min_glyph_area,
        contrast_threshold=contrast_threshold,
        min_cluster_size=min_cluster_size,
    ).mask


def ignore_text_regions(
    pixels: np.ndarray,
    read_result: TextReadResult,
) -> np.ndarray:
    """Шаг 2 («игнорировать прочитанный текст»): закрашивает уже прочитанные текстовые
    области и их внутренние петли локальным фоном до квантования и выделения контуров.
    """
    rgba = np.asarray(pixels, dtype=np.uint8)
    mask = read_result.mask
    if mask is None or not np.any(mask) or np.all(mask):
        return rgba
    cleaned = rgba.copy()
    return _propagate_local_background(cleaned, np.asarray(mask, dtype=bool), max_iters=64)


def remove_text_from_image(
    pixels: np.ndarray,
    max_glyph_area: int = 240,
) -> tuple[np.ndarray, np.ndarray]:
    """Сначала читает текст (read_text_regions), затем игнорирует его (ignore_text_regions)."""
    rgba = np.asarray(pixels, dtype=np.uint8)
    read_res = read_text_regions(rgba, max_glyph_area=max_glyph_area)
    cleaned = ignore_text_regions(rgba, read_res)
    return cleaned, read_res.mask


def suppress_ignored_color(
    pixels: np.ndarray,
    ignore_rgb: tuple[int, int, int] | None,
    color_tolerance: float = 24.0,
) -> np.ndarray:
    """Подавляет выбранный цвет, заменяя его локальным фоном соседних пикселей."""
    rgba = np.asarray(pixels, dtype=np.uint8)
    if ignore_rgb is None or rgba.size == 0:
        return rgba

    return suppress_ignored_colors(rgba, [ignore_rgb], color_tolerance)


def suppress_ignored_colors(pixels, colors, color_tolerance=24.0, max_glyph_area=240):
    """Build a union mask from unchanged pixels; replace in one pass."""
    rgba = np.asarray(pixels, dtype=np.uint8)
    rgb = rgba[:, :, :3].astype(np.int16)
    mask = np.zeros(rgba.shape[:2], dtype=bool)
    threshold = max(0.0, float(color_tolerance)) ** 2
    for color in colors:
        delta = rgb - np.asarray(color, dtype=np.int16)
        mask |= np.einsum('ijk,ijk->ij', delta, delta, dtype=np.int32) <= threshold
    mask &= rgba[:, :, 3] > 0
    if not mask.any() or mask.all():
        return rgba
    # Fill only small enclosed counters of compact selected-color components.
    # Never fill the interior of a large map border or transparent background.
    if _HAS_SCIPY and max_glyph_area > 0:
        labels, _ = _label_binary_8(mask)
        counts = np.bincount(labels.ravel())
        for cid, bounds in enumerate(_scipy_find_objects(labels), 1):
            if bounds is None or counts[cid] > max_glyph_area * 4:
                continue
            h, w = (sl.stop - sl.start for sl in bounds)
            if min(h, w) < 3 or h*w > max_glyph_area * 16 or max(h,w) > 8*min(h,w):
                continue
            padded = tuple(slice(max(0, sl.start-2), min(mask.shape[i], sl.stop+2))
                           for i, sl in enumerate(bounds))
            sub = labels[padded] == cid
            closed = _scipy_closing(sub, structure=np.ones((3,3), bool)) | sub
            holes = _scipy_fill_holes(closed) & ~sub
            if holes.any():
                inner, n = _scipy_label(holes)
                sizes = np.bincount(inner.ravel(), minlength=n+1)
                allowed = (sizes <= max_glyph_area * 2) & (sizes <= counts[cid]*3)
                allowed[0] = False
                mask[padded] |= allowed[inner] & (rgba[padded][:,:,3] > 0)
    return _propagate_local_background(rgba.copy(), mask, max_iters=64)


def suppress_text_components(
    component_labels: np.ndarray,
    areas: list[int],
    source_values: list[int],
    max_glyph_area: int = 240,
    min_cluster_size: int = 2,
    cluster_gap: int = 14,
    max_glyph_aspect: float = 8.0,
) -> tuple[np.ndarray, list[int], list[int]]:
    """Поглощает остаточные мелкие текстовые компоненты и внутренние фрагменты букв."""
    labels = np.asarray(component_labels, dtype=np.int32).copy()
    if labels.ndim != 2:
        raise ValueError("component_labels must be a 2D array")

    num_components = len(areas)
    if num_components == 0 or labels.size == 0:
        return labels, list(areas), list(source_values)

    h, w = labels.shape
    areas_arr = np.asarray(areas, dtype=np.int64)
    # Only small regions can enter cand_mask. Avoid collecting coordinates
    # and bounding boxes for millions of pixels in large land masses.
    small = (areas_arr > 0) & (areas_arr <= max_glyph_area)
    if not small.any():
        return labels, list(areas), list(source_values)
    valid = (labels >= 0) & (labels < num_components)
    yy, xx = np.nonzero(valid & small[labels.clip(0, num_components-1)])
    if yy.size == 0:
        return labels, list(areas), list(source_values)

    cids = labels[yy, xx]
    min_x = np.full(num_components, w, dtype=np.int32)
    max_x = np.full(num_components, -1, dtype=np.int32)
    min_y = np.full(num_components, h, dtype=np.int32)
    max_y = np.full(num_components, -1, dtype=np.int32)

    np.minimum.at(min_x, cids, xx)
    np.maximum.at(max_x, cids, xx)
    np.minimum.at(min_y, cids, yy)
    np.maximum.at(max_y, cids, yy)

    bw = np.maximum(1, max_x - min_x + 1)
    bh = np.maximum(1, max_y - min_y + 1)
    fill_ratio = areas_arr / np.maximum(1.0, (bw * bh).astype(np.float64))
    aspect = np.maximum(bw / bh.astype(np.float64), bh / bw.astype(np.float64))

    cand_mask = (
        (max_x >= min_x)
        & (areas_arr > 0)
        & (areas_arr <= max_glyph_area)
        & (aspect <= max_glyph_aspect)
        & ~((areas_arr >= 32) & (fill_ratio > 0.85))
    )
    candidates = np.flatnonzero(cand_mask)
    if candidates.size == 0:
        return labels, list(areas), list(source_values)

    arr_x0 = min_x[candidates].astype(np.float32)
    arr_y0 = min_y[candidates].astype(np.float32)
    arr_x1 = max_x[candidates].astype(np.float32)
    arr_y1 = max_y[candidates].astype(np.float32)
    arr_bh = bh[candidates].astype(np.float32)
    arr_cy = 0.5 * (arr_y0 + arr_y1)

    n_cand = candidates.size
    parent = np.arange(n_cand, dtype=np.intp)
    sizes = np.ones(n_cand, dtype=np.intp)
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    # Spatial sweep: only compare candidates whose horizontal boxes can meet.
    order = np.argsort(arr_x0)
    sorted_x = arr_x0[order]
    reach = max(float(cluster_gap), float(arr_bh.max()) * 1.2)
    for k, i in enumerate(order):
        stop = np.searchsorted(sorted_x, arr_x1[i] + reach, side="right")
        js = order[k+1:stop]
        mh = np.maximum(arr_bh[i], arr_bh[js])
        lh = np.minimum(arr_bh[i], arr_bh[js])
        dy = np.maximum(0, np.maximum(arr_y0[i]-arr_y1[js], arr_y0[js]-arr_y1[i]))
        good = ((arr_x0[js]-arr_x1[i] <= np.maximum(cluster_gap, mh*1.2))
                & (dy <= np.maximum(5, mh*0.65))
                & (mh <= lh*2.6)
                & (np.abs(arr_cy[i]-arr_cy[js]) <= mh*0.85))
        for j in js[good]:
            u, v = find(i), find(j)
            if u != v:
                if sizes[u] < sizes[v]:
                    u, v = v, u
                parent[v] = u
                sizes[u] += sizes[v]
    text_cids = [int(cid) for i, cid in enumerate(candidates)
                 if sizes[find(i)] >= min_cluster_size or areas_arr[cid] <= 12]

    if not text_cids:
        return labels, list(areas), list(source_values)

    is_text_id = np.zeros(num_components, dtype=bool)
    is_text_id[np.asarray(text_cids, dtype=np.intp)] = True
    safe_idx = np.clip(labels, 0, num_components - 1)
    unresolved = (labels >= 0) & is_text_id[safe_idx]

    if not unresolved.any() or unresolved.all():
        return labels, list(areas), list(source_values)

    if _HAS_SCIPY:
        known = ~unresolved
        ny, nx = _scipy_edt(unresolved, return_distances=False, return_indices=True)
        labels[unresolved] = labels[ny[unresolved], nx[unresolved]]
        unresolved[:] = False
    else:
        for _ in range(32):
            if not unresolved.any():
                break
            progressed = False
            if h > 1:
                dst = unresolved[1:, :] & (~unresolved[:-1, :])
                if dst.any():
                    labels[1:, :][dst] = labels[:-1, :][dst]
                    unresolved[1:, :][dst] = False
                    progressed = True
                dst = unresolved[:-1, :] & (~unresolved[1:, :])
                if dst.any():
                    labels[:-1, :][dst] = labels[1:, :][dst]
                    unresolved[:-1, :][dst] = False
                    progressed = True
            if w > 1:
                dst = unresolved[:, 1:] & (~unresolved[:, :-1])
                if dst.any():
                    labels[:, 1:][dst] = labels[:, :-1][dst]
                    unresolved[:, 1:][dst] = False
                    progressed = True
                dst = unresolved[:, :-1] & (~unresolved[:, 1:])
                if dst.any():
                    labels[:, :-1][dst] = labels[:, 1:][dst]
                    unresolved[:, :-1][dst] = False
                    progressed = True
            if not progressed:
                break

    valid_labels = labels[labels >= 0]
    if valid_labels.size == 0:
        return np.full_like(labels, -1), [], []

    max_id = int(valid_labels.max())
    present = np.zeros(max_id + 1, dtype=bool)
    present[np.unique(valid_labels)] = True
    unique_ids = np.flatnonzero(present)

    remap = np.full(max_id + 1, -1, dtype=np.int32)
    remap[unique_ids] = np.arange(unique_ids.size, dtype=np.int32)

    new_labels = np.full_like(labels, -1)
    pos_mask = labels >= 0
    new_labels[pos_mask] = remap[labels[pos_mask]]

    counts = np.bincount(new_labels[pos_mask].ravel(), minlength=unique_ids.size)
    new_areas = counts.tolist()

    src_arr = np.asarray(source_values, dtype=np.int32)
    if src_arr.size > 0:
        safe_u = np.clip(unique_ids, 0, src_arr.size - 1)
        new_source_values = np.where(unique_ids < src_arr.size, src_arr[safe_u], -1).tolist()
    else:
        new_source_values = [-1] * int(unique_ids.size)

    return new_labels, new_areas, new_source_values
