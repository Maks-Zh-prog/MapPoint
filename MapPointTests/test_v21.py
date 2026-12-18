"""Regression cases for selection through labels and transparent PNGs."""
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_fill_holes

from MapPoint.MapPointCore.image_loader import load_image
from MapPoint.MapPointCore.merge import merge_components
from MapPoint.MapPointCore.svg_selection import SelectionLayer
from MapPoint.MapPointCore.text_filter import read_text_regions, ignore_text_regions
from MapPoint.pipeline import vectorize


def capital(letter):
    im = np.full((96,135,4), (190,165,140,255), np.uint8)
    im[30:57,31:34,:3] = 15
    if letter in 'PR':
        im[30:33,31:48,:3] = 15
        im[42:45,31:48,:3] = 15
        im[30:45,45:48,:3] = 15
        im[33:42,34:45,:3] = 255
        if letter=='R':
            for j in range(12):
                im[45+j,37+j:40+j,:3] = 15
    elif letter=='L':
        im[54:57,31:47,:3] = 15
    return im


def test_isolated_capitals_have_no_remaining_inner_islands():
    for letter in 'PRLI':
        im = capital(letter)
        old = im.copy()
        read = read_text_regions(im)
        if letter in 'PR':
            assert read.mask[38,40] and any(r.has_interior_loop for r in read.regions)
        assert np.all(ignore_text_regions(im,read)==im[0,0]), letter
        assert np.array_equal(old,im)
        result = vectorize(im)
        assert len(result.contours)==1 and len(result.areas)==1
        assert len(vectorize(im,ignore_text=False,exclude_black=False).areas)>1


def test_gap_in_counter_and_colour_picker():
    im = capital('P')
    im[30:33,38] = im[0,0]
    for colour in (None, [(15,15,15)]):
        result = vectorize(im, ignore_rgb=colour)
        assert len(result.areas)==1


def test_border_and_disabling_single_strokes():
    im = capital('I')
    im[2:94,85:87,:3] = 15
    r = read_text_regions(im)
    assert r.mask[38,32] and not r.mask[:,85:87].any()
    assert not read_text_regions(im,single_letters=False).mask[38,32]
    assert len(vectorize(im,single_letters=False,exclude_black=False).areas)==3


def test_svg_layer_uses_png_coordinates_without_changing_original(tmp_path):
    im = np.full((97,203,4),(160,130,220,255),np.uint8)
    im[20:77,20:160,:3] = (230,65,56)
    im[30:50,70:90,3] = 0
    file = tmp_path/'source.png'
    Image.fromarray(im).save(file)
    original = file.read_bytes()
    source = load_image(file)
    result = vectorize(source.pixels,max_dimension=100,ignore_text=False)
    layer = SelectionLayer(result,source.width,source.height)
    cid = layer.pick(30,40)
    bg = layer.pick(10,10)
    assert cid>=0 and bg>=0 and bg!=cid
    assert layer.pick(75,42)==-1 and layer.pick(-1,0)==-1
    assert not layer.contains(cid,75,42)
    doc = ET.fromstring(layer.svg(cid))
    assert doc.attrib['viewBox']=='0 0 203 97'
    assert doc[0].attrib['fill-rule']=='evenodd'
    assert doc[0].attrib['d'].count('M')==2
    merged = SelectionLayer(merge_components(result,cid,bg),203,97)
    assert merged.pick(10,10)==cid and merged.pick(75,42)==-1
    assert original==file.read_bytes() and np.array_equal(source.pixels,im)
    assert list(tmp_path.iterdir())==[file]


def test_photo_cleaning_preserves_the_base_and_two_main_colours():
    rng = np.random.default_rng(42)
    im = np.full((120,220,4), (210,175,145,255),np.uint8)
    im[:,110:,:3] = (70,180,90)
    im[rng.random(im.shape[:2]) < .02,:3] = 10
    original = im.copy()
    result = vectorize(im,photo_mode=True,ignore_text=False)
    assert np.array_equal(im,original)
    assert len(result.areas)==2 and result.component_labels[60,30]!=result.component_labels[60,170]


def test_font_matrix():
    # Windows may have only the Microsoft fonts, Linux usually has DejaVu.
    tested = 0
    for name in ('DejaVuSans','DejaVuSans-Bold','DejaVuSans-Oblique','DejaVuSerif',
                 'LiberationSans-Regular','LiberationSerif-Regular','arial','times'):
        try:
            ImageFont.truetype(name+'.ttf',12)
        except OSError:
            continue
        for size in (12,18,24,32,44,58):
            font = ImageFont.truetype(name+'.ttf',size)
            for letter in ('P','R','L','I','PRLI'):
                for light in (False,True):
                    bg = (46,70,85) if light else (202,185,140)
                    image = Image.new('RGBA',(360,170),bg)
                    ImageDraw.Draw(image).text((44,40),letter,font=font,
                                               fill='white' if light else (20,24,33))
                    im = np.array(image)
                    ink = im[:,:,0]!=im[0,0,0]
                    im[binary_fill_holes(ink)&~ink,:3] = 0 if light else 255
                    read = read_text_regions(im)
                    clean = ignore_text_regions(im,read)
                    assert np.all(clean==im[0,0]), (name,size,letter,light)
                    tested += 1
    if not tested:
        import unittest
        raise unittest.SkipTest('No test fonts available')
    print(f'{tested} font cases')


def test_photo_similar_tones_and_alpha():
    im = np.full((125,240,4), (210,175,145,255), np.uint8)
    im[:,60:120,:3] = (205,173,149)
    im[:,120:,:3] = (70,180,90)
    im[30:85,146:204,3] = 0
    original = im.copy()
    result = vectorize(im, photo_mode=True, ignore_text=False)
    assert np.array_equal(im,original)
    assert result.component_labels[60,30]==result.component_labels[60,90]
    assert result.component_labels[60,30]!=result.component_labels[60,130]
    assert (result.component_labels[30:85,146:204]==-1).all()
