"""Экспорт результата в JSON."""
import json
def export_json(result, path, width, height):
    """Сохраняет размеры, палитру, площади компонент и координаты контуров."""
    payload={"width":width,"height":height,"palette":result.palette,"areas":result.areas,
             "contours":[{"component_id":c["component_id"],"closed":c["closed"],
                          "is_hole":bool(c.get("is_hole",False)),"points":c["points"]} for c in result.contours]}
    with open(path,"w",encoding="utf-8") as f:
        json.dump(payload,f,ensure_ascii=False,indent=2)
