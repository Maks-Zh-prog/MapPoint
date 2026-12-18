"""Public contract for the library, independent of the desktop and current directory."""
import json
import sys
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw
import pytest
import MapPointCore as mp
from MapPointCore.__main__ import main


@pytest.fixture
def sample(tmp_path):
    im = Image.new("RGBA", (180, 110), "#99ccff")
    draw = ImageDraw.Draw(im)
    draw.rectangle((20, 10, 99, 89), fill="#dd7733")
    draw.rectangle((40, 30, 59, 49), fill="#00000000")
    path = tmp_path / "Пример карты.png"
    im.save(path)
    return path


def test_headless_import():
    code = """
import sys
for name in ['PySide6', 'MapPoint', 'cairosvg']:
    sys.modules[name] = None
import MapPointCore as mp
import numpy as np
assert mp.select(np.full((20, 24, 4), 255, np.uint8), 3, 5).areas == [480]
assert mp.__version__ == '2.5.7'
"""
    subprocess.run([sys.executable, "-B", "-c", code], check=True)


def test_select_and_export(sample, tmp_path):
    raw = sample.read_bytes()
    region = mp.select_file(sample, 25, 22, clean=False)
    assert region.areas == [80*80 - 20*20]
    assert len(mp.extract_contour_points(region.contours, 0)) == 2
    assert mp.pick(region, 25, 22) == 0
    assert mp.pick(region, 44, 44) is None
    assert mp.pick(region, 120, 22) is None
    assert mp.pick(region, -1, 0) is None
    for ext in ["json", "svg", "html", "js"]:
        target = tmp_path / ("export." + ext)
        assert mp.save(region, target) == target and target.stat().st_size
    data = json.loads((tmp_path / "export.json").read_text())
    assert (data["width"], data["height"]) == region.image_size
    assert sum(c["is_hole"] for c in data["contours"]) == 1
    assert ET.parse(tmp_path / "export.svg").getroot().get("viewBox") == "0 0 180 110"
    assert sample.read_bytes() == raw


def test_classic_coordinates_and_union(sample):
    full = mp.vectorize_file(sample, ignore_text=False, max_dimension=90)
    assert full.component_labels.shape == (55, 90)
    a, b = mp.pick(full, 25, 22), mp.pick(full, 140, 50)
    assert a != b and None not in (a, b)
    joined = mp.merge_components(full, a, b)
    assert mp.pick(joined, 140, 50) == a
    assert mp.pick(full, 140, 50) == b
    image = mp.load_image(sample)
    prev = mp.select(image.pixels, 25, 22, clean=False)
    combined = mp.select(image.pixels, 140, 50, union=prev.component_labels == 0, clean=False)
    assert combined.areas == [180*110-400]
    assert mp.pick(combined, 45, 40) is None


def test_localized_errors_and_invalid_inputs(sample, tmp_path):
    original = mp.language()
    try:
        for code, text in [('ru', 'непрозрачной'), ('en', 'opaque'), ('de', 'Bild')]:
            mp.set_language(code)
            with pytest.raises(ValueError) as err:
                mp.select_file(sample, -1, 30)
            assert text.lower() in str(err.value).lower()
    finally:
        mp.set_language(original)
    with pytest.raises(ValueError):
        mp.select_file(sample, 45, 44)
    with pytest.raises(ValueError):
        mp.select_file(sample, 25, 30, union=np.ones((1,1)))
    with pytest.raises(ValueError):
        mp.vectorize(np.zeros((10,20,3), np.uint8))
    with pytest.raises(ValueError):
        mp.save(mp.vectorize_file(sample), tmp_path / "out.png")


def test_command(sample, tmp_path):
    dest = tmp_path / "result.json"
    previous = mp.language()
    try:
        main([str(sample), str(dest), "--at", "25", "22"])
        assert len(json.loads(dest.read_text())["areas"]) == 1
        with pytest.raises(SystemExit) as exc:
            main([str(sample), str(dest)])
        assert exc.value.code != 0
        main([str(sample), str(dest), "--force"])
        assert len(json.loads(dest.read_text())["areas"]) > 1
        with pytest.raises(SystemExit):
            main([str(dest), str(dest), "--force"])
    finally:
        mp.set_language(previous)


def test_svg_import_if_installed(tmp_path):
    pytest.importorskip("cairosvg")
    path = tmp_path / "input.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="70" height="50">'
                    '<rect width="70" height="50" fill="#bb8822"/>'
                    '<text x="10" y="24">Test</text></svg>', encoding="utf-8")
    assert mp.vectorize_file(path).areas == [70 * 50]
    assert mp.select_file(path, 5, 5).areas == [70 * 50]
