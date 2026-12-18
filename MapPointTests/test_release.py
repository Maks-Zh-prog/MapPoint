"""Public-facing files, workflow safety and offline documents."""
from pathlib import Path
import json
import re
import struct
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def test_library_sources_and_notices():
    notices = (ROOT / 'THIRD_PARTY_NOTICES.md').read_text(encoding='utf-8')
    for name in ('LGPL-3.0.txt', 'GPL-3.0.txt', 'SOURCES.txt'):
        assert name in notices
        assert (ROOT/'LICENSES'/name).is_file()
    names = set()
    for entry in (ROOT/'LICENSES/SOURCES.txt').read_text().splitlines():
        digest, url = entry.split()
        assert re.fullmatch('[a-f0-9]{64}', digest)
        src = urlparse(url)
        assert src.scheme == 'https' and src.hostname in {'download.qt.io','files.pythonhosted.org'}
        names.add(src.path.split('/')[-1])
    assert names == {n+'-everywhere-src-6.12.1.tar.xz' for n in
                     ['qtbase','qtsvg','qttranslations','qtimageformats','pyside-setup']} | {'cairosvg-2.9.1.tar.gz'}


def test_examples_and_icon():
    docs = ROOT/'MapPointDocs'
    assert struct.unpack_from('<HHH', (docs/'MapPoint.ico').read_bytes()) == (0,1,7)
    data = json.loads((docs/'examples/combined.json').read_text())
    assert (data['width'], data['height']) == (1120,680)
    assert data['contours']
    for name in ('merevale','redcliff'):
        s = (docs/'examples'/(name+'.js')).read_text().strip()
        assert s.startswith('const '+name+' = ') and s.endswith(';')
        assert len(json.loads(s.split(' = ')[1][:-1])) > 10


def test_no_automatic_publication():
    config = (ROOT/'.github/workflows/checks.yml').read_text()
    assert 'contents: read' in config and 'contents: write' not in config
    assert 'github.event.repository.private' not in config
    assert 'gh release create' not in config
    assert 'MapPoint-2.5.8-Windows-x64.zip' in config
