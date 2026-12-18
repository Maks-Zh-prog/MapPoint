"""Загрузка растровых и векторных изображений в RGBA."""
from .i18n import tr
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image


@dataclass
class ImageData:
    """Изображение и исходный путь; pixels имеет форму (H, W, 4), dtype uint8."""
    pixels: np.ndarray
    source_path: str = ""
    svg_text_removed: bool = False

    @property
    def width(self):
        return int(self.pixels.shape[1])

    @property
    def height(self):
        return int(self.pixels.shape[0])


def _local_name(tag: str) -> str:
    """Возвращает локальное имя XML-тега без namespace."""
    return tag.rsplit("}", 1)[-1].lower()


def strip_svg_text_elements(svg_content: str) -> str:
    """Удаляет SVG-элементы text/tspan, не затрагивая path и геометрию."""
    try:
        root = ET.fromstring(svg_content)
    except ET.ParseError as exc:
        raise ValueError(tr('Некорректный SVG/XML: {}', exc)) from exc

    # Сохраняем стандартные пространства имён, чтобы не создавать ns0 в обычном SVG.
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

    for parent in root.iter():
        for child in list(parent):
            if _local_name(child.tag) in {"text", "tspan"}:
                # Хвост содержит текст/пробелы после закрывающего тега — сохраняем его.
                if child.tail:
                    previous = list(parent).index(child) - 1
                    if previous >= 0:
                        siblings = list(parent)
                        siblings[previous].tail = (siblings[previous].tail or "") + child.tail
                    else:
                        parent.text = (parent.text or "") + child.tail
                parent.remove(child)

    return ET.tostring(root, encoding="unicode")


def load_image(path: str, ignore_svg_text: bool = True) -> ImageData:
    """Загружает растровое изображение или SVG (для SVG требуется CairoSVG)."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(path)

    if p.suffix.lower() == ".svg":
        raw_svg = p.read_text(encoding="utf-8", errors="replace")
        if ignore_svg_text:
            raw_svg = strip_svg_text_elements(raw_svg)
        try:
            import cairosvg
        except (ImportError, OSError) as exc:
            raise RuntimeError(
                tr('Для импорта SVG установите CairoSVG и системную библиотеку Cairo.')
            ) from exc
        try:
            png_bytes = cairosvg.svg2png(bytestring=raw_svg.encode("utf-8"))
            with Image.open(BytesIO(png_bytes)) as im:
                arr = np.asarray(im.convert("RGBA"), dtype=np.uint8).copy()
        except Exception as exc:
            raise RuntimeError(tr('Не удалось преобразовать SVG: {}', exc)) from exc
        return ImageData(arr, str(p.resolve()), svg_text_removed=ignore_svg_text)

    with Image.open(p) as im:
        arr = np.asarray(im.convert("RGBA"), dtype=np.uint8).copy()
    return ImageData(arr, str(p.resolve()))


def resize_image(data: ImageData, max_dimension: int = 2000) -> ImageData:
    """Уменьшает изображение до max_dimension, сохраняя пропорции; не увеличивает."""
    if max_dimension < 1:
        raise ValueError("max_dimension must be positive")
    h, w = data.pixels.shape[:2]
    scale = min(1.0, max_dimension / max(w, h))
    if scale == 1.0:
        return data
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    im = Image.fromarray(data.pixels, "RGBA").resize(size, Image.Resampling.LANCZOS)
    return ImageData(np.asarray(im, dtype=np.uint8).copy(), data.source_path, data.svg_text_removed)
