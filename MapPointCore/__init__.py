"""MapPointCore public API. No desktop application or display required."""
from .atlas import select
from .pipeline import VectorizationResult, vectorize
from .image_loader import ImageData, load_image, resize_image
from .merge import merge_components
from .transform import transform_contours, transform_point
from .svg_selection import SelectionLayer
from .i18n import language, set_language
from .MapPointExport.coords_export import extract_contour_points, format_coordinates
from .MapPointExport.javascript_export import export_javascript, javascript_text
from .MapPointExport.svg_export import export_svg
from .MapPointExport.json_export import export_json
from .MapPointExport.html_export import export_html
from .api import select_file, vectorize_file, save, pick

__version__ = "2.5.8"
__all__ = [
    "ImageData", "VectorizationResult", "SelectionLayer", "load_image", "resize_image",
    "select", "vectorize", "select_file", "vectorize_file", "pick", "save",
    "merge_components", "transform_contours", "transform_point", "format_coordinates",
    "extract_contour_points", "javascript_text", "export_javascript", "export_svg",
    "export_json", "export_html", "language", "set_language",
]
