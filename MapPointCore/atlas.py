"""Click selection from Historical Atlas 20. Works without a web server."""
from .i18n import tr
import math
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

from .pipeline import VectorizationResult
from .merge import join_masks
from .cartography import black_ink, map_lines, clean_labels, restore_background
from .city import city_mask
from .fields import field_mask
from .engraving import select_engraving, fill_specks
from .text_filter import read_text_regions, ignore_text_regions, suppress_ignored_colors
from .contour import trace_contours
from .fit import simplify_polyline


def subdivide(points, spacing):
    """Retain corners and split long edges, including the closing edge."""
    if spacing <= 0:
        return points
    output = []
    for (x,y),(a,b) in zip(points,points[1:]+points[:1]):
        count = max(1,math.ceil(math.hypot(a-x,b-y)/spacing))
        output.append((x,y))
        for t in range(1,count):
            output.append((round(x+(a-x)*t/count,3),round(y+(b-y)*t/count,3)))
    return output


def select(pixels, x, y, mode='color', *, rgb=36, gap=11, width=14,
           repair=0, annex=True, tolerance=.8, detail=1600, clean=True,
           singles=True, glyph=240, smooth=False, ignored=(), ignore_tol=24,
           union=None, spacing=0, protect=True, exclude_black=True):
    """Trace a single region on a uint8 RGBA array at integer source coordinates."""
    if not isinstance(x, (int, np.integer)) or not isinstance(y, (int, np.integer)):
        raise ValueError("x and y must be integer pixel coordinates")
    x, y = int(x), int(y)
    if detail <= 0 or repair < 0:
        raise ValueError("detail must be positive and repair must be non-negative")
    if pixels.ndim != 3 or pixels.shape[2] != 4 or pixels.dtype != np.uint8:
        raise ValueError("Expected uint8 pixels of shape (height, width, 4)")
    h,w = pixels.shape[:2]
    if union is not None:
        union = np.asarray(union, dtype=bool)
        if union.shape != (h,w):
            raise ValueError("union must match the source image height and width")
    if not (0 <= x < w and 0 <= y < h and pixels[y,x,3]):
        raise ValueError(tr('Щёлкните по непрозрачной части изображения.'))
    if exclude_black and black_ink(pixels[y,x]):
        raise ValueError(tr('Чёрный цвет исключён. Щёлкните по заливке или отключите «Исключать чёрный».'))
    image = Image.fromarray(pixels)
    size = max(w,h)
    if mode=='color':
        image.thumbnail((detail,detail), Image.Resampling.NEAREST)
    else:
        target = 1360 if size<1080 and mode=='river' else 1536
        factor = min(2.4,target/size) if size>=600 else 1.
        image = image.resize((max(1,round(w*factor)),max(1,round(h*factor))),
                             Image.Resampling.LANCZOS)
    sx,sy = w/image.width,h/image.height
    i,j = int(x/sx),int(y/sy)
    alpha = np.asarray(image.getchannel('A'))>0
    if not alpha[j,i]:
        raise ValueError(tr('Выберите точку дальше от прозрачного края.'))
    text_mask = None
    if mode=='color':
        a = np.asarray(image)
        lines = map_lines(pixels,alpha.shape,ignored,ignore_tol,repair) if protect else np.zeros_like(alpha)
        lines &= alpha
        area = max(12,round(glyph/(sx*sy)))
        if ignored:
            a = suppress_ignored_colors(a,ignored,ignore_tol,area if clean else 0)
        if clean:
            detected = read_text_regions(a,max_glyph_area=area,single_letters=singles)
            clean_labels(a,detected,lines,area)
            text_mask = detected.mask
            a = restore_background(a,text_mask,lines)
        if exclude_black:
            lines |= black_ink(a) & alpha
        if smooth:
            a = np.asarray(Image.fromarray(a).filter(ImageFilter.MedianFilter(3)))
        delta = a[:,:,:3].astype(np.int16)-a[j,i,:3]
        match = (np.einsum('ijk,ijk->ij',delta,delta,dtype=np.int32)<=rgb*rgb)&alpha
        if lines[j,i]:
            if exclude_black:
                raise ValueError(tr('Чёрный цвет исключён. Щёлкните по заливке или отключите «Исключать чёрный».'))
            match = lines.copy()
        else:
            match &= ~lines
        if repair and not lines[j,i]:
            k = 2*repair+1
            match &= ~ndi.minimum_filter(ndi.maximum_filter(~match,k),k)
        if not match[j,i]:
            raise ValueError(tr('Уменьшите ремонт или щёлкните дальше от края.'))
        labels,_ = ndi.label(match)
        mask = labels==labels[j,i]
        if smooth:
            mask |= ndi.binary_closing(mask)&alpha
        mask = fill_specks(mask,repair**2)&alpha
        mask &= lines if lines[j,i] else ~lines
    else:
        gray = np.asarray(image.convert('L'),dtype=np.float32)
        if factor>1.01:
            gray += min(2.4,(factor-1)*2.4)*(gray-ndi.gaussian_filter(gray,1.3))
        if mode=='city':
            mask,_ = city_mask(gray,alpha,i,j,gap,annex)
        elif mode=='field':
            mask,_ = field_mask(gray,alpha,i,j,gap)
        elif mode in ('river','hatch'):
            mask = select_engraving(gray,alpha,i,j,mode,gap,width)
            if mode=='river' and width==14 and mask.sum()<12:
                mask = select_engraving(gray,alpha,i,j,mode,gap,9)
        else:
            raise ValueError(tr('Неизвестный способ выделения.'))
    if mask.sum() < (1 if mode=='color' else 12):
        raise ValueError(tr('Область не найдена. Попробуйте другую точку или измените настройки.'))
    # Keep one raster grid for Shift unions, even when the modes used
    # different analysis resolutions. Trace once, in source coordinates.
    if mask.shape!=(h,w):
        mask = np.asarray(Image.fromarray(mask).resize((w,h),Image.Resampling.NEAREST))
    mask = mask & (pixels[:,:,3]>0)
    if not mask.any():
        raise ValueError(tr('Область слишком мала.'))
    if union is not None:
        ink = None
        if mode == 'color' and exclude_black:
            if lines.shape != (h,w):
                lines = np.asarray(Image.fromarray(lines).resize((w,h),Image.Resampling.NEAREST))
            ink = (lines | black_ink(pixels)) & (pixels[:,:,3]>0)
            # Opening can trim a strip of fill at corners. Recover only
            # pixels touching ink that match a selected neighbouring fill.
            selected = mask | union
            fringe = ndi.maximum_filter(ink,3) & ~selected & ~ink & (pixels[:,:,3]>0)
            yy,xx = np.nonzero(fringe & ndi.maximum_filter(selected,3))
            for dy,dx in ((0,-1),(0,1),(-1,0),(1,0),(-1,-1),(-1,1),(1,-1),(1,1)):
                ny,nx = (yy+dy).clip(0,h-1),(xx+dx).clip(0,w-1)
                ok = selected[ny,nx]
                diff = pixels[yy,xx,:3].astype(np.int16)-pixels[ny,nx,:3]
                ok &= np.max(np.abs(diff),axis=1)<=16
                ink[yy[ok],xx[ok]] = True
        mask = join_masks(mask, union & (pixels[:,:,3]>0), ink)
    yy,xx = np.flatnonzero(mask.any(axis=1)),np.flatnonzero(mask.any(axis=0))
    left,top = int(xx[0]),int(yy[0])
    crop = mask[top:yy[-1]+1,left:xx[-1]+1]
    if sum(np.count_nonzero(np.diff(crop,axis=k)) for k in (0,1))>150000:
        raise ValueError(tr('Слишком сложная граница. Включите сглаживание или измените допуск.'))
    loops = trace_contours(np.where(crop,0,-1))
    for loop in loops:
        pts = simplify_polyline(loop['points'],tolerance,closed=True)
        loop['points'] = subdivide([(int(u)+left,int(v)+top) for u,v in pts],spacing)
        loop.pop('other_sides',None)
        loop.pop('edge_other_sides',None)
    color = tuple(map(int,pixels[y,x,:3]))
    return VectorizationResult([color],np.where(mask,0,-1).astype('b'),[int(mask.sum())],
        [0],loops,image_size=(w,h),coordinate_transforms={},text_mask=text_mask)
