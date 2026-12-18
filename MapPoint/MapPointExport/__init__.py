"""Compatibility imports for scripts written for MapPoint 2.5.1."""
from importlib import import_module
import sys

__all__ = ['coords_export', 'html_export', 'javascript_export', 'json_export', 'svg_export']
for _name in __all__:
    _module = import_module(f"MapPointCore.MapPointExport.{_name}")
    globals()[_name] = _module
    sys.modules[f"{__name__}.{_name}"] = _module
