"""Compatibility imports for scripts written for MapPoint 2.5.1."""
from importlib import import_module
import sys

__all__ = ['cartography', 'city', 'components', 'contour', 'enclosure', 'engraving', 'fields', 'fit', 'image_loader', 'merge', 'polygon', 'quantize', 'refine_source', 'selection', 'subpixel', 'svg_selection', 'text_filter', 'transform']
for _name in __all__:
    _module = import_module(f"MapPointCore.{_name}")
    globals()[_name] = _module
    sys.modules[f"{__name__}.{_name}"] = _module
