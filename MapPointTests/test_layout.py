"""Detect stale imports and resource paths when repacking the desktop application."""
import importlib
import re
from pathlib import Path

from MapPoint import resources
from MapPoint.i18n import LANGUAGES, catalog

ROOT = Path(__file__).resolve().parents[1]


def test_modules_import_from_this_copy():
    for path in [*(ROOT/'MapPoint').rglob('*.py'), *(ROOT/'MapPointCore').rglob('*.py')]:
        if path in (ROOT/'MapPoint/pipeline.py', ROOT/'MapPoint/atlas.py'):
            # These paths intentionally resolve to the installed core modules.
            assert importlib.import_module('MapPoint.'+path.stem) is importlib.import_module('MapPointCore.'+path.stem)
            continue
        parts = path.relative_to(ROOT).with_suffix('').parts
        if parts[-1] == '__init__':
            parts = parts[:-1]
        module = importlib.import_module('.'.join(parts))
        assert Path(module.__file__).resolve() == path


def test_readme_links_resolve():
    links = re.findall(r'\]\(([^)]+)\)', (ROOT/'README.md').read_text(encoding='utf-8'))
    assert links
    for target in links:
        if '://' not in target:
            assert (ROOT/target).is_file(), target


def test_resources_outside_project_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    catalog.cache_clear()
    assert resources.NOTICES.is_file()
    for lang in LANGUAGES:
        if lang != 'ru':
            assert catalog(lang)
        for kind in ('guide', 'quick', 'license'):
            path = resources.DOCS / f'{kind}.{lang}.md'
            assert path.read_text(encoding='utf-8').startswith('# ')
    assert (ROOT/'LICENSE').read_bytes() == (resources.DOCS/'license.ru.md').read_bytes()


def test_desktop_uses_the_installed_api():
    import MapPointCore as mp
    from MapPoint.MapPointUI import main_window
    from MapPoint.MapPointCore.image_loader import ImageData
    from MapPoint.MapPointExport.json_export import export_json
    assert main_window.vectorize is mp.vectorize
    assert main_window.select is mp.select
    assert ImageData is mp.ImageData
    assert export_json is mp.export_json


def test_sample_borders_are_unselectable_and_ids_valid():
    from MapPointCore import load_image, vectorize
    import numpy as np
    image = load_image(ROOT/'MapPointDocs/sample.png')
    result = vectorize(image.pixels)
    ink = (image.pixels[:,:,:3] == 18).all(axis=2)
    assert ink.sum() > 1000
    assert np.all(result.component_labels[ink] == -1)
    assert all(0 <= n < len(result.palette) for n in result.source_values)
