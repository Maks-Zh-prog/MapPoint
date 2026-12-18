"""Black is a barrier by default, never a region, even on a two-colour map."""
import json
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image
import pytest

import MapPointCore as mp
from MapPointCore.__main__ import main
from MapPointCore.selection import component_at


def split_map(ink=0):
    data = np.full((120, 200, 4), (232, 198, 129, 255), np.uint8)
    data[:, 90:110, :3] = ink
    return data


@pytest.mark.parametrize('ink', [0, 15, 24])
@pytest.mark.parametrize('limit', [100, 200])
def test_border_is_not_an_object(ink, limit):
    data = split_map(ink)
    old = data.copy()
    result = mp.vectorize(data, colors=2, max_dimension=limit)
    assert len(result.areas) == len(result.contours) == 2
    assert mp.pick(result, 10, 55) != mp.pick(result, 170, 55)
    assert mp.pick(result, 95, 55) is None
    assert component_at(result.component_labels, limit//2, 20) is None
    assert result.palette == [(232, 198, 129)]
    assert np.array_equal(data, old)
    assert not (mp.select(data, 10, 55, rgb=255).component_labels[:,90:] >= 0).any()
    with pytest.raises(ValueError):
        mp.select(data, 95, 55)


def test_all_black_and_manual_opt_in():
    data = split_map()
    data[:,:,:3] = 0
    result = mp.vectorize(data, photo_mode=True)
    assert result.areas == result.palette == result.contours == []
    assert (result.component_labels == -1).all()
    other = split_map()
    assert len(mp.vectorize(other, exclude_black=False).areas) == 3
    assert mp.select(other, 100, 10, exclude_black=False).areas == [2400]


def test_export_has_no_border_and_cli_uses_english(tmp_path):
    source = tmp_path / 'map.png'
    data = split_map()
    data[:,110:,:3] = (85, 165, 90)
    Image.fromarray(data).save(source)
    result = mp.vectorize(data, colors=2, ignore_text=False)
    assert len(result.palette)==2
    mp.save(result, tmp_path/'map.json')
    doc = json.loads((tmp_path/'map.json').read_text())
    assert len(doc['contours']) == 2 and sum(doc['areas']) == 21600
    assert [0,0,0] not in doc['palette']
    mp.save(result, tmp_path/'map.svg')
    assert len(ET.parse(tmp_path/'map.svg').getroot()) == 2
    previous = mp.language()
    try:
        main([str(source),str(tmp_path/'map.html')])
        html = (tmp_path/'map.html').read_text(encoding='utf-8')
        assert 'lang="en"' in html and html.count('<path data-id=') == 2
        main([str(source),str(tmp_path/'all.json'),'--include-black'])
        assert len(json.loads((tmp_path/'all.json').read_text())['areas']) == 3
    finally:
        mp.set_language(previous)
