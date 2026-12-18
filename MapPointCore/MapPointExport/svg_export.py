"""Сохранение контуров в SVG (без текстовых элементов)."""


def export_svg(result, path, width, height):
    """Записывает контуры компонент в SVG; текстовые надписи игнорируются."""
    palette = result.palette
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
    ]
    grouped = {}
    for loop in result.contours:
        if loop.get("is_text", False):
            continue
        pts = loop["points"]
        if len(pts) < 3:
            continue
        d = "M " + " L ".join(f"{x} {y}" for x, y in pts) + " Z"
        cid = loop["component_id"]
        source_value = result.source_values[cid] if cid < len(result.source_values) else -1
        color = palette[source_value] if 0 <= source_value < len(palette) else (180, 180, 180)
        fill = "#%02x%02x%02x" % tuple(color)
        grouped.setdefault(cid, (fill, []))[1].append(d)
    for fill, paths in grouped.values():
        d = " ".join(paths)
        parts.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="none"/>')
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
