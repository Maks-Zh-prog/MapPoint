"""Affine-преобразования координат контуров MapPoint."""
from .i18n import tr
from copy import deepcopy


def transform_point(point, dx=0.0, dy=0.0, scale=1.0, origin=(0.0, 0.0)):
    ox, oy = origin
    x, y = point
    return (ox + (float(x) - ox) * float(scale) + float(dx),
            oy + (float(y) - oy) * float(scale) + float(dy))


def transform_contours(contours, dx=0.0, dy=0.0, scale=1.0, component_id=None, origin=(0.0, 0.0)):
    """Возвращает копию контуров; component_id=None означает все компоненты."""
    if float(scale) <= 0:
        raise ValueError(tr('Масштаб должен быть больше нуля'))
    result = deepcopy(contours)
    for contour in result:
        if component_id is not None and int(contour["component_id"]) != int(component_id):
            continue
        contour["points"] = [transform_point(p, dx, dy, scale, origin) for p in contour["points"]]
    return result
