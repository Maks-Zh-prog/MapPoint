"""Выбор связной области по координатам пикселя изображения."""
import numpy as np


def component_at(labels: np.ndarray, x: int, y: int) -> int | None:
    """Возвращает ID компоненты под пикселем или None для выхода за границы."""
    a = np.asarray(labels)
    if a.ndim != 2:
        raise ValueError("labels must be a 2D array")
    if x < 0 or y < 0 or y >= a.shape[0] or x >= a.shape[1]:
        return None
    value = int(a[y, x])
    return value if value >= 0 else None
