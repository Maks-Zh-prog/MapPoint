"""Быстрая маркировка 4-связных компонент одинаковых меток."""
from dataclasses import dataclass
import numpy as np

try:
    from scipy.ndimage import label as _scipy_label
except ImportError:
    _scipy_label = None


@dataclass
class Components:
    """labels — карта ID компоненты; areas — количество пикселей по ID."""
    labels: np.ndarray
    areas: list[int]
    source_values: list[int]


def _connected_components_scipy(src: np.ndarray, min_area: int) -> Components:
    h, w = src.shape
    out = np.full((h, w), -1, dtype=np.int32)
    areas, values = [], []
    cid = 0

    structure = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.int32)
    for val in np.unique(src):
        val_int = int(val)
        comp_map, n_comp = _scipy_label(src == val, structure=structure)
        if n_comp <= 0:
            continue
        counts = np.bincount(comp_map.ravel(), minlength=n_comp + 1)
        mask = comp_map != 0
        out[mask] = comp_map[mask] + cid - 1
        areas.extend(counts[1:].tolist())
        values.extend([val_int] * n_comp)
        cid += n_comp

    return Components(out, areas, values)


def connected_components(pixel_labels: np.ndarray, min_area: int = 1) -> Components:
    """Находит 4-связные компоненты; мелкие области сохраняют свои связные группы."""
    src = np.asarray(pixel_labels)
    if src.ndim != 2:
        raise ValueError("pixel_labels must be a 2D array")
    if min_area < 1:
        raise ValueError("min_area must be >= 1")
    if src.size == 0:
        return Components(np.empty(src.shape, dtype=np.int32), [], [])

    if _scipy_label is not None:
        return _connected_components_scipy(src, min_area)

    h, w = src.shape
    out = np.full((h, w), -1, dtype=np.int32)
    areas, values = [], []
    cid = 0
    for y in range(h):
        for x in range(w):
            if out[y, x] != -1:
                continue
            value = int(src[y, x])
            stack = [(y, x)]
            out[y, x] = -2
            cells = []
            while stack:
                cy, cx = stack.pop()
                cells.append((cy, cx))
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and out[ny, nx] == -1 and int(src[ny, nx]) == value:
                        out[ny, nx] = -2
                        stack.append((ny, nx))
            if len(cells) >= min_area:
                for cy, cx in cells:
                    out[cy, cx] = cid
                areas.append(len(cells))
                values.append(value)
                cid += 1
            else:
                for cy, cx in cells:
                    out[cy, cx] = -3

    next_id = cid
    for y in range(h):
        for x in range(w):
            if out[y, x] == -3:
                stack = [(y, x)]
                out[y, x] = -4
                cells = []
                while stack:
                    cy, cx = stack.pop()
                    cells.append((cy, cx))
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < h and 0 <= nx < w and out[ny, nx] == -3:
                            out[ny, nx] = -4
                            stack.append((ny, nx))
                for cy, cx in cells:
                    out[cy, cx] = next_id
                areas.append(len(cells))
                values.append(int(src[y, x]))
                next_id += 1
    return Components(out, areas, values)
