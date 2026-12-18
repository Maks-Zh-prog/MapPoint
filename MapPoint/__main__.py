"""MapPoint desktop entry point."""
import sys
from PySide6.QtWidgets import QApplication
from . import __version__
from .MapPointUI.main_window import MainWindow


def _self_test(window):
    """Check resources and processing from the built application."""
    import numpy as np
    from MapPointCore import pick, vectorize
    from MapPointCore.i18n import catalog as core_catalog
    from .i18n import LANGUAGES, catalog
    from .resources import DOCS, NOTICES
    order = [window.language_box.itemData(i) for i in range(window.language_box.count())]
    if order != list(LANGUAGES) or order[0] != "en":
        raise RuntimeError("Incorrect language menu")
    for code in LANGUAGES:
        if code != 'ru' and not (catalog(code) and core_catalog(code)):
            raise RuntimeError(f"Missing translations for {code}")
        for kind in ('guide', 'quick', 'license'):
            (DOCS / f"{kind}.{code}.md").read_text(encoding="utf-8")
    NOTICES.read_text(encoding="utf-8")
    sample = np.full((100, 160, 4), (240, 197, 120, 255), np.uint8)
    sample[:, 70:90, :3] = 0
    result = vectorize(sample)
    if len(result.areas) != 2 or pick(result, 80, 50) is not None:
        raise RuntimeError("Black border processing failed")
    window.close()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MapPoint")
    app.setApplicationVersion(__version__)
    window = MainWindow()
    window.show()
    if '--self-test' in sys.argv:
        app.processEvents()
        _self_test(window)
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
