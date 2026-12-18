"""Оптимизированное извлечение и форматирование координат контуров и пикселей."""
from ..i18n import tr
import json
import numpy as np


def _number(value):
    fval = float(value)
    ival = int(fval)
    return ival if fval == ival else round(fval, 3)


def extract_contour_points(contours: list[dict], component_id: int) -> list[list[tuple[float, float]]]:
    """Возвращает список контуров (каждый контур — список точек (x, y)) для выбранного component_id."""
    cid_target = int(component_id)
    return [
        [(float(x), float(y)) for x, y in c["points"]]
        for c in contours
        if int(c["component_id"]) == cid_target
    ]


def extract_pixel_coords(
    component_labels: np.ndarray,
    component_id: int,
    scale_factor: float = 1.0,
) -> list[tuple[int, int]]:
    """Возвращает список координат (x, y) всех пикселей, принадлежащих component_id."""
    ys, xs = np.nonzero(np.asarray(component_labels) == int(component_id))
    if scale_factor != 1.0 and scale_factor > 0:
        inv = 1.0 / scale_factor
        xs_scaled = np.rint(xs * inv).astype(np.int32).tolist()
        ys_scaled = np.rint(ys * inv).astype(np.int32).tolist()
        return list(zip(xs_scaled, ys_scaled))
    return list(zip(xs.tolist(), ys.tolist()))


def format_coordinates(
    result,
    component_id: int,
    mode: str = "contour",
    fmt: str = "js_array",
    var_name: str = "province_1",
) -> tuple[str, int]:
    """Форматирует координаты выбранной области в строку кода и возвращает (текст, кол-во точек)."""
    safe_name = var_name.strip() or f"province_{component_id}"
    scale = float(getattr(result, "scale_factor", 1.0))

    if mode == "pixels":
        pts = extract_pixel_coords(result.component_labels, component_id, scale_factor=scale)
        transform = getattr(result, "coordinate_transforms", {}).get(int(component_id))
        if transform:
            from ..transform import transform_point
            pts = [tuple(round(v, 3) for v in transform_point(p, **transform)) for p in pts]
        rings = [pts] if pts else []
    else:
        rings = extract_contour_points(result.contours, component_id)
        pts = [pt for ring in rings for pt in ring]

    total_points = len(pts)

    if fmt == "js_array":
        if mode == "contour" and len(rings) > 1:
            rings_str = [
                "  [" + ", ".join(f"[{_number(x)}, {_number(y)}]" for x, y in ring) + "]"
                for ring in rings
            ]
            return f"const {safe_name} = [\n" + ",\n".join(rings_str) + "\n];\n", total_points
        inner = ", ".join(f"[{_number(x)}, {_number(y)}]" for x, y in pts)
        return f"const {safe_name} = [{inner}];\n", total_points

    if fmt == "js_objects":
        if mode == "contour" and len(rings) > 1:
            rings_str = [
                "  [" + ", ".join(f"{{x: {_number(x)}, y: {_number(y)}}}" for x, y in ring) + "]"
                for ring in rings
            ]
            return f"const {safe_name} = [\n" + ",\n".join(rings_str) + "\n];\n", total_points
        inner = ", ".join(f"{{x: {_number(x)}, y: {_number(y)}}}" for x, y in pts)
        return f"const {safe_name} = [{inner}];\n", total_points

    if fmt == "python_list":
        if mode == "contour" and len(rings) > 1:
            rings_str = [
                "    [" + ", ".join(f"({_number(x)}, {_number(y)})" for x, y in ring) + "]"
                for ring in rings
            ]
            return f"{safe_name} = [\n" + ",\n".join(rings_str) + "\n]\n", total_points
        inner = ", ".join(f"({_number(x)}, {_number(y)})" for x, y in pts)
        return f"{safe_name} = [{inner}]\n", total_points

    if fmt == "json":
        payload = {
            "id": safe_name,
            "componentId": int(component_id),
            "mode": mode,
            "count": total_points,
            "points": [[_number(x), _number(y)] for x, y in pts],
        }
        if mode == "contour" and len(rings) > 1:
            payload["contours"] = [
                [[_number(x), _number(y)] for x, y in ring] for ring in rings
            ]
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n", total_points

    if fmt == "svg_points":
        return " ".join(f"{_number(x)},{_number(y)}" for x, y in pts), total_points

    if fmt == "csv":
        lines_out = ["x,y"] + [f"{_number(x)},{_number(y)}" for x, y in pts]
        return "\n".join(lines_out) + "\n", total_points

    raise ValueError(tr('Неизвестный формат координат: {}', fmt))
