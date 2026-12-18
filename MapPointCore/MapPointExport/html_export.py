"""Standalone offline map with compound SVG paths and component IDs."""
import json
from ..i18n import tr, language
from pathlib import Path

def export_html(result, path, width, height):
    groups = {}
    for c in result.contours:
        if c.get('is_text') or len(c['points']) < 3:
            continue
        groups.setdefault(int(c['component_id']), []).append(c)
    shapes = []
    data = []
    for cid, rings in groups.items():
        source = result.source_values[cid] if cid < len(result.source_values) else -1
        color = result.palette[source] if 0 <= source < len(result.palette) else (180,180,180)
        d = ' '.join('M '+' L '.join(f'{float(x):.6g} {float(y):.6g}' for x,y in c['points'])+' Z' for c in rings)
        shapes.append(f'<path data-id="{cid}" d="{d}" fill="#{tuple(color)[0]:02x}{tuple(color)[1]:02x}{tuple(color)[2]:02x}" fill-rule="evenodd"/>')
        data.append({'id':cid,'contours':[{'isHole':bool(c.get('is_hole')), 'points':[[float(x),float(y)] for x,y in c['points']]} for c in rings]})
    # Fit transformed geometry, including negative coordinates.
    points = [p for item in data for ring in item['contours'] for p in ring['points']]
    x0=min([0]+[p[0] for p in points]); y0=min([0]+[p[1] for p in points])
    x1=max([width]+[p[0] for p in points]); y1=max([height]+[p[1] for p in points])
    html = f'''<!doctype html><html lang="{language()}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>MapPoint</title><style>body{{margin:1rem;font:16px system-ui;background:#eee}}svg{{width:100%;height:80vh;background:white}}path{{cursor:pointer}}path:hover,path.selected{{stroke:#222;stroke-width:2;vector-effect:non-scaling-stroke}}</style><p id="status">{tr('Выберите область')}</p><svg viewBox="{x0} {y0} {max(1,x1-x0)} {max(1,y1-y0)}">{''.join(shapes)}</svg><script>const provinces = {json.dumps(data,allow_nan=False)};document.querySelector('svg').addEventListener('click',e=>{{if(!e.target.matches('path'))return;document.querySelectorAll('.selected').forEach(p=>p.classList.remove('selected'));e.target.classList.add('selected');document.getElementById('status').textContent={json.dumps(tr('Область')+' ',ensure_ascii=False)}+e.target.dataset.id;}});</script></html>'''
    Path(path).write_text(html,encoding='utf-8')
