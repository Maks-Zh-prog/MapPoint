"""Квантование RGBA-изображения до ограниченной палитры."""
from dataclasses import dataclass
import numpy as np
from PIL import Image

@dataclass
class QuantizedImage:
    """labels — индекс палитры для каждого пикселя; palette — RGB-цвета."""
    labels: np.ndarray
    palette: list[tuple[int, int, int]]

def quantize_rgba(pixels: np.ndarray, colors: int = 16, *, exclude=None) -> QuantizedImage:
    """Сводит изображение к colors цветам через Pillow MEDIANCUT; прозрачность сохраняется как отдельная метка."""
    if colors < 1 or colors > 256:
        raise ValueError("colors must be between 1 and 256")
    rgba = np.asarray(pixels, dtype=np.uint8)
    transparent = rgba[:,:,3] == 0
    if exclude is not None:
        transparent |= exclude
    if transparent.all():
        return QuantizedImage(np.zeros(transparent.shape, dtype=np.int32), [])
    # Ink must not consume a palette slot or darken neighbouring fills.
    if transparent.any():
        rgb = Image.fromarray(rgba[~transparent,:3].reshape(1,-1,3))
    else:
        rgb = Image.fromarray(rgba).convert("RGB")
    q = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    labels = np.asarray(q, dtype=np.int32)
    palette_raw = q.getpalette() or []
    count = int(labels.max()) + 1 if labels.size else 0
    palette = [tuple(palette_raw[i*3:i*3+3]) for i in range(count)]
    if transparent.any():
        output = np.full(transparent.shape, len(palette), dtype=np.int32)
        output[~transparent] = labels.ravel()
    else:
        output = labels.copy()
    return QuantizedImage(output, palette)
