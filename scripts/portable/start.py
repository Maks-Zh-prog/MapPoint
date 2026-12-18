"""Portable entry point. The embedded interpreter uses an isolated ._pth file."""
import os
from pathlib import Path
import sys
import tempfile
import traceback


def run():
    base = Path(__file__).resolve().parent
    handles = []
    if sys.platform == 'win32':
        for name in ('PySide6', 'shiboken6'):
            handles.append(os.add_dll_directory(str(base/name)))
        os.environ['QT_PLUGIN_PATH'] = str(base/'PySide6'/'plugins')
        os.environ.pop('QT_QPA_PLATFORM_PLUGIN_PATH', None)
    if '--self-test' in sys.argv:
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        from MapPointCore import load_image, vectorize, save, merge_components, pick
        import numpy as np
        import json
        image = load_image(base/'MapPointDocs'/'sample.png')
        assert len(vectorize(image.pixels).areas) >= 2
        im = np.full((100, 160, 4), (240, 197, 120, 255), np.uint8)
        im[:, 70:75, :3] = 0
        im[:, 75:, :3] = (120, 190, 245)
        r = vectorize(im)
        assert pick(r, 72, 50) is None
        r = merge_components(r, pick(r, 20, 50), pick(r, 90, 50))
        assert len(r.contours) == 1
        with tempfile.TemporaryDirectory() as folder:
            for ext in ('.svg', '.html', '.js', '.json'):
                target = save(r, Path(folder)/('Карта 1'+ext))
                assert target.stat().st_size
            assert len(json.loads(target.read_text(encoding='utf-8'))['contours']) == 1
    from MapPoint.__main__ import main
    return main()


if __name__ == '__main__':
    try:
        raise SystemExit(run())
    except Exception:
        if sys.platform == 'win32' and '--self-test' not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, traceback.format_exc(), 'MapPoint', 16)
        raise
