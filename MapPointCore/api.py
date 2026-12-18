"""File helpers for the same operations used in the desktop editor."""
from pathlib import Path
from .image_loader import load_image
from .atlas import select
from .pipeline import vectorize, VectorizationResult
from .svg_selection import SelectionLayer
from .MapPointExport.javascript_export import export_javascript
from .MapPointExport.svg_export import export_svg
from .MapPointExport.json_export import export_json
from .MapPointExport.html_export import export_html


def select_file(path, x: int, y: int, mode="color", *, ignore_svg_text=True,
                **options) -> VectorizationResult:
    """Select a region at an original-image pixel. All options go to select()."""
    image = load_image(path, ignore_svg_text=ignore_svg_text)
    options.setdefault("clean", not image.svg_text_removed)
    return select(image.pixels, x, y, mode, **options)


def vectorize_file(path, *, ignore_svg_text=True, **options) -> VectorizationResult:
    """Trace all components. All options go to vectorize()."""
    image = load_image(path, ignore_svg_text=ignore_svg_text)
    options.setdefault("svg_text_already_removed", image.svg_text_removed)
    return vectorize(image.pixels, **options)


def _size(result):
    if not result.image_size:
        raise ValueError("Missing source image dimensions")
    return result.image_size


def pick(result: VectorizationResult, x: int, y: int) -> int | None:
    """Find a region in source coordinates. Background and out-of-bounds return None."""
    component = SelectionLayer(result, *_size(result)).pick(x, y)
    return int(component) if component >= 0 else None


_EXPORTERS = {".json": export_json, ".svg": export_svg,
              ".html": export_html, ".js": export_javascript}


def save(result: VectorizationResult, path) -> Path:
    """Write all outlines in original coordinates using the file extension."""
    target = Path(path)
    writer = _EXPORTERS.get(target.suffix.lower())
    if writer is None:
        raise ValueError("Output must be .json, .svg, .html or .js")
    writer(result, target, *_size(result))
    return target
