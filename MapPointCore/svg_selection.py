"""Transient vector geometry for picking. The SVG lives only in memory."""
from .polygon import bounds_of, in_polygon


class SelectionLayer:
    """One even-odd SVG path per component, built lazily when selected.

    Selection always uses map coordinates. dx/dy/scale in this editor
    affect the exported coordinates only.
    """

    def __init__(self, result, width, height):
        self.width, self.height = width, height
        self.rings = {}
        self.labels = result.component_labels
        transforms = result.coordinate_transforms or {}
        for contour in result.contours:
            cid = int(contour['component_id'])
            pts = contour['points']
            if len(pts) < 3 or contour.get('is_text'):
                continue
            if cid in transforms:
                tr = transforms[cid]
                scale, dx, dy = tr['scale'], tr['dx'], tr['dy']
                pts = [((x-dx)/scale, (y-dy)/scale) for x, y in pts]
            self.rings.setdefault(cid, []).append((bounds_of([pts]), pts))

    def contains(self, cid, x, y):
        inside = False
        for (x0,y0,x1,y1), pts in self.rings.get(cid, ()):
            if x0 <= x < x1 and y0 <= y < y1 and in_polygon((x,y), pts):
                inside = not inside
        return inside

    def pick(self, x, y):
        """Use the raster as a spatial index, test the actual polygon at the click."""
        if not (0 <= x < self.width and 0 <= y < self.height):
            return -1
        h,w = self.labels.shape
        u,v = int(x*w/self.width), int(y*h/self.height)
        hint = int(self.labels[v,u])
        if hint < 0 or self.contains(hint,x,y):
            return hint
        # Simplification may move a shared edge. Check nearby alternatives,
        # keeping the pixel selection if a gap has opened between the paths.
        checked = {hint, -1}
        for value in self.labels[max(0,v-10):v+11,max(0,u-10):u+11].flat:
            cid = int(value)
            if cid not in checked:
                if self.contains(cid,x,y):
                    return cid
                checked.add(cid)
        return hint

    def svg(self, cid):
        """Serialize just the highlighted object, including holes and islands."""
        paths = []
        for _, pts in self.rings.get(cid, ()):
            paths.append('M'+' L'.join(f'{float(x):.6f} {float(y):.6f}' for x,y in pts)+' Z')
        if not paths:
            return b''
        w,h = self.width,self.height
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                f'viewBox="0 0 {w} {h}"><path fill-rule="evenodd" '
                f'fill="#ffbe1e" fill-opacity="0.45" stroke="#f39012" '
                f'stroke-width="1" stroke-linejoin="round" d="{" ".join(paths)}"/></svg>').encode('ascii')
