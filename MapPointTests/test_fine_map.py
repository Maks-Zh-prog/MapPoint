"""Whole-map tracing must keep borders and not trace printed place names."""
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytest

from MapPointCore import vectorize, pick


def font(size, serif=True):
    names = ('DejaVuSerif.ttf', 'times.ttf') if serif else ('DejaVuSans-Bold.ttf', 'arialbd.ttf')
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    pytest.skip("No matching test font")


def holes(result, cid):
    return [ring for ring in result.contours if ring['component_id']==cid and ring['is_hole']]


@pytest.mark.parametrize('limit', [600, 450, 300])
def test_one_pixel_faded_border_same_fill(limit):
    im = Image.new("RGBA", (600,350), "#f8cb71")
    d = ImageDraw.Draw(im)
    for x in range(600):
        if x not in (300,301):
            d.point((x, int(165+.2*(x-300))), fill=(165,140,90))
    d.text((300,70), 'KINGDOM OF', font=font(32), anchor='mm', fill='#332516')
    d.text((300,109), 'POLAND', font=font(32), anchor='mm', fill='#332516')
    source = np.array(im)
    result = vectorize(source, colors=27, max_dimension=limit, repair=1, ignore_rgb=[(255,255,255)])
    top, bottom = pick(result, 15, 15), pick(result, 565, 300)
    assert top != bottom and None not in (top, bottom)
    assert not holes(result, top) and not holes(result, bottom)
    assert np.array_equal(source, np.asarray(im))
    if limit==600:
        broken = vectorize(source, repair=0)
        assert pick(broken, 15, 15)==pick(broken, 565, 300)


@pytest.mark.parametrize('size,limit', [(14,300), (22,200), (32,600), (45,600)])
def test_serif_counters_do_not_become_enclaves(size, limit):
    im = Image.new('RGBA',(600,175),'#f4cb70')
    for y, msg in [(55, 'KINGDOM OF'), (112, 'POLAND')]:
        ImageDraw.Draw(im).text((300,y),msg,font=font(size),anchor='mm',fill='#332516')
    r = vectorize(np.array(im),colors=27,max_dimension=limit)
    assert len(r.areas)==1 and len(r.contours)==1
    assert r.text_mask.any()
    if size==32:
        untouched = vectorize(np.array(im),ignore_text=False)
        assert len(untouched.areas)>1 and not untouched.text_mask.any()


@pytest.mark.parametrize('photo', [False, True])
def test_jpeg_label_halos(photo):
    im = Image.new('RGB',(840,540),'#f8cb71')
    d = ImageDraw.Draw(im)
    for y, msg in [(100,'KINGDOM OF'), (153,'POLAND'), (400,'HUNGARY')]:
        d.text((400,y),msg,font=font(48,False),anchor='mm',fill='#38291d')
    d.line([(x,270+int(np.sin(x/47)*25+np.sin(x/7)*4)) for x in range(840)],
           fill=(132,111,76),width=1)
    stream=BytesIO()
    im.save(stream, 'JPEG', quality=84)
    pixels=np.array(Image.open(stream).convert('RGBA'))
    r=vectorize(pixels,colors=27,photo_mode=photo,ignore_rgb=[(255,255,255)])
    assert np.unique(r.component_labels[:200]).size==1
    assert np.unique(r.component_labels[335:]).size==1
    assert pick(r,40,30)!=pick(r,800,400)


def test_real_enclave_and_transparent_lake_survive():
    im=Image.new('RGBA',(640,380),'#f8cb71')
    d=ImageDraw.Draw(im)
    d.text((260,92),'REGION',font=font(28),anchor='mm',fill='#332516')
    d.polygon([(100,142),(156,135),(183,163),(161,195),(102,184)],
              outline=(158,131,92),width=1)
    d.rectangle((400,100,430,121),fill=(0,0,0,0))
    r=vectorize(np.array(im),max_dimension=320)
    land=pick(r,10,10)
    inside=pick(r,130,165)
    assert inside is not None and inside!=land
    assert pick(r,415,112) is None
    assert len(holes(r,land))==2
