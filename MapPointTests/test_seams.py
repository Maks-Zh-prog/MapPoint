import json
import numpy as np
import MapPointCore as mp
import pytest


def sample(width):
    y,x=np.indices((120,180))
    edge=70+(13*np.sin(y/9)).astype(int)
    pixels=np.empty((120,180,4),np.uint8)
    pixels[:]=(241,175,38,255)
    pixels[x>=edge]=(0,0,0,255)
    pixels[x>=edge+width]=(157,211,93,255)
    return pixels


@pytest.mark.parametrize('width',[1,4,9])
@pytest.mark.parametrize('direct',[False,True])
def test_join_ink(tmp_path,width,direct):
    pixels=sample(width)
    original=pixels.copy()
    if direct:
        first=mp.select(pixels,20,60,repair=1)
        result=mp.select(pixels,135,60,repair=1,union=first.component_labels==0)
    else:
        first=mp.vectorize(pixels)
        result=mp.merge_components(first,mp.pick(first,20,60),mp.pick(first,135,60))
    assert np.array_equal(pixels,original)
    assert np.any(first.component_labels<0)
    assert sum(result.areas)==120*180, np.sum(result.component_labels<0)
    assert len(result.contours)==1
    mp.export_json(result,tmp_path/'map.json',180,120)
    assert len(json.loads((tmp_path/'map.json').read_text())['contours'])==1


def test_keep_other_regions_and_transparency():
    p=sample(4)
    p[:,130:]=(57,120,229,255)
    p[25:35,20:30,3]=0
    src=mp.vectorize(p)
    a,b,c=[mp.pick(src,x,50) for x in (10,110,155)]
    result=mp.merge_components(src,a,b)
    assert np.all(result.component_labels[:,130:]==c)
    assert np.all(result.component_labels[25:35,20:30]==-1)
    assert sum(result.areas)==120*180-100
    assert sum(r['is_hole'] for r in result.contours)==1


def test_transparent_channel_and_separate_islands():
    p=sample(4)
    p[p[:,:,0]==0,3]=0
    src=mp.vectorize(p)
    result=mp.merge_components(src,mp.pick(src,20,60),mp.pick(src,135,60))
    direct=mp.select(p,135,60,union=mp.select(p,20,60).component_labels==0)
    for r in (result,direct):
        assert len(r.contours)==2
        assert (r.component_labels[p[:,:,3]==0]==-1).all()
