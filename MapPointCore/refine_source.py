"""Band-limited bilateral source filter for subpixel edge measurements.

Classification must continue to use the original raster. This module creates
a separate measurement copy: only pixels within MAX_PLATEAU_REACH of a
region boundary are filtered; all other pixels remain byte-identical.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np


DEFAULT_RADIUS = 4
DEFAULT_SIGMA_SPATIAL = 1.8
DEFAULT_SIGMA_RANGE = 60.0
MAX_PLATEAU_REACH = 12


@dataclass(frozen=True)
class RasterImage:
    """RGBA raster in uint8 form, stored as an array of shape (height,width,4)."""
    data: np.ndarray

    @property
    def height(self) -> int:
        return int(self.data.shape[0])

    @property
    def width(self) -> int:
        return int(self.data.shape[1])


def _validate_labels(labels, width: int, height: int) -> np.ndarray:
    arr = np.asarray(labels)
    if arr.shape != (height, width):
        raise ValueError("labels shape must match image height and width")
    return arr


def _dilate_1d(mask: np.ndarray, radius: int, horizontal: bool) -> np.ndarray:
    """Separable square dilation using forward/backward nearest-true sweeps."""
    h, w = mask.shape
    out = np.zeros_like(mask, dtype=bool)
    lines = h if horizontal else w
    line_len = w if horizontal else h
    for line in range(lines):
        if horizontal:
            indices = [(line, p) for p in range(line_len)]
        else:
            indices = [(p, line) for p in range(line_len)]
        dist = [line_len + 1] * line_len
        d = line_len + 1
        for p, (y, x) in enumerate(indices):
            d = 0 if mask[y, x] else d + 1
            dist[p] = d
        d = line_len + 1
        for p in range(line_len - 1, -1, -1):
            y, x = indices[p]
            d = 0 if mask[y, x] else d + 1
            dist[p] = min(dist[p], d)
        for p, (y, x) in enumerate(indices):
            out[y, x] = dist[p] <= radius
    return out


def boundary_band(labels, radius: int = MAX_PLATEAU_REACH) -> np.ndarray:
    """Marks label boundaries and their square (Chebyshev) dilation."""
    arr = np.asarray(labels)
    if arr.ndim != 2:
        raise ValueError("labels must be a 2D array")
    h, w = arr.shape
    seed = np.zeros((h, w), dtype=bool)
    if w > 1:
        diff = arr[:, 1:] != arr[:, :-1]
        seed[:, 1:] |= diff
        seed[:, :-1] |= diff
    if h > 1:
        diff = arr[1:, :] != arr[:-1, :]
        seed[1:, :] |= diff
        seed[:-1, :] |= diff
    if radius <= 0:
        return seed
    return _dilate_1d(_dilate_1d(seed, radius, True), radius, False)


def bilateral_for_measurement(
    image: RasterImage | np.ndarray,
    band: np.ndarray,
    radius: int = DEFAULT_RADIUS,
    sigma_spatial: float = DEFAULT_SIGMA_SPATIAL,
    sigma_range: float = DEFAULT_SIGMA_RANGE,
) -> RasterImage:
    """Bilateral-filters only `band`; source is not mutated.

    Spatial weights use exp(-distance²/(2*sigma_spatial²)); range weights use
    the sum of squared RGBA channel differences and sigma_range.
    """
    src = image.data if isinstance(image, RasterImage) else np.asarray(image)
    if src.ndim != 3 or src.shape[2] != 4:
        raise ValueError("image must have shape (height,width,4)")
    if src.dtype != np.uint8:
        raise ValueError("image must use uint8 channel values")
    h, w, _ = src.shape
    mask = np.asarray(band, dtype=bool)
    if mask.shape != (h, w):
        raise ValueError("band shape must match image")
    if radius < 0 or sigma_spatial <= 0 or sigma_range <= 0:
        raise ValueError("invalid bilateral filter parameters")

    out = src.copy()
    if not mask.any():
        return RasterImage(out)

    offsets = []
    spatial_denom = 2.0 * sigma_spatial * sigma_spatial
    range_denom = 2.0 * sigma_range * sigma_range
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            spatial = math.exp(-(dx * dx + dy * dy) / spatial_denom)
            offsets.append((dy, dx, spatial))

    src_f = src.astype(np.float64, copy=False)
    for y, x in np.argwhere(mask):
        center = src_f[y, x]
        weighted = np.zeros(4, dtype=np.float64)
        weight_sum = 0.0
        for dy, dx, spatial in offsets:
            ny, nx = y + dy, x + dx
            if ny < 0 or ny >= h or nx < 0 or nx >= w:
                continue
            delta = src_f[ny, nx] - center
            range_sq = float(np.dot(delta, delta))
            weight = spatial * math.exp(-range_sq / range_denom)
            weighted += weight * src_f[ny, nx]
            weight_sum += weight
        if weight_sum:
            # Match Uint8ClampedArray assignment semantics (round + clamp).
            out[y, x] = np.clip(np.floor(weighted / weight_sum + 0.5), 0, 255).astype(np.uint8)
    return RasterImage(out)


def refine_source_for(
    image: RasterImage | np.ndarray,
    labels,
    radius: int = DEFAULT_RADIUS,
    sigma_spatial: float = DEFAULT_SIGMA_SPATIAL,
    sigma_range: float = DEFAULT_SIGMA_RANGE,
) -> RasterImage:
    """Build the boundary band and return a denoised measurement-only copy."""
    src = image.data if isinstance(image, RasterImage) else np.asarray(image)
    if src.ndim != 3 or src.shape[2] != 4:
        raise ValueError("image must have shape (height,width,4)")
    label_map = _validate_labels(labels, src.shape[1], src.shape[0])
    band = boundary_band(label_map, MAX_PLATEAU_REACH)
    return bilateral_for_measurement(
        image, band, radius=radius,
        sigma_spatial=sigma_spatial, sigma_range=sigma_range
    )
