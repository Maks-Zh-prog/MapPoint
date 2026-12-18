"""Экспорт координат контуров в JavaScript."""
import json


def javascript_text(result, width, height, component_id=None, variable_name="mapPoint"):
    """Возвращает готовый JS-фрагмент с точками в исходных координатах.

    Точки представлены объектами {x, y}; каждый контур содержит componentId,
    isHole и массив points. Если component_id задан, экспортируется только
    выбранная компонента.
    """
    if not variable_name.isidentifier():
        raise ValueError("variable_name must be a valid JavaScript identifier")
    contours = []
    for contour in result.contours:
        cid = int(contour["component_id"])
        if component_id is not None and cid != int(component_id):
            continue
        contours.append({
            "componentId": cid,
            "isHole": bool(contour.get("is_hole", False)),
            "points": [{"x": _number(x), "y": _number(y)} for x, y in contour["points"]],
        })
    payload = {
        "width": int(width),
        "height": int(height),
        "contours": contours,
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    return f"const {variable_name} = {serialized};\n"


def _number(value):
    value = float(value)
    return int(value) if value.is_integer() else value


def export_javascript(result, path, width, height, component_id=None,
                      variable_name="mapPoint"):
    """Сохраняет готовый к вставке в JS файл."""
    content = javascript_text(
        result, width, height, component_id=component_id,
        variable_name=variable_name,
    )
    with open(path, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
