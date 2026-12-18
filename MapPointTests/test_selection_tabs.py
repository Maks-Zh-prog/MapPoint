"""Check the first-run controls using real tab and canvas clicks."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from unittest.mock import patch

from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog
from MapPoint.MapPointUI.main_window import MainWindow
from MapPoint.i18n import language, set_language
from MapPoint.resources import DOCS


def test_visible_selection_tabs(tmp_path):
    app = QApplication.instance() or QApplication([])
    previous = language()
    settings = QSettings(str(tmp_path/'prefs.ini'), QSettings.IniFormat)
    with patch('MapPoint.MapPointUI.languages.QSettings', return_value=settings):
        w = MainWindow()
    w.resize(1000, 620)
    w.show()
    try:
        app.processEvents()
        assert w.language_box.currentData() == 'en'
        assert not settings.contains('preferredLanguage')
        assert w.method.currentData() == 'classic'
        assert not w.method.tabIcon(1).isNull()
        for code, label in [('en','By color'), ('ru','По цвету'), ('de','Nach Farbe')]:
            w.language_box.setCurrentIndex(w.language_box.findData(code))
            for i in [1, 2, 0]:
                app.processEvents()
                viewport = w.tool_scroll.viewport()
                assert w.method.tabText(1) == label
                assert w.method.isVisible()
                for j in range(3):
                    tab = w.method.tabRect(j)
                    assert w.method.rect().contains(tab)
                    assert viewport.rect().contains(w.method.mapTo(viewport, tab.bottomRight()))
                    assert viewport.rect().contains(w.method.mapTo(viewport, tab.topLeft()))
                QTest.mouseClick(w.method, Qt.LeftButton, Qt.NoModifier, w.method.tabRect(i).center())
                app.processEvents()
                assert w.method.currentIndex() == i
                assert w.rgb.isVisible() == (i == 1)
                assert w.gap.isVisible() == (i == 2)
                assert w.colors.isVisible() == w.run_btn.isVisible() == (i == 0)
                assert w.direct_hint.isVisible() == (i != 0)
                placeholder = w.coords_preview.placeholderText()
                assert (w.run_btn.text() in placeholder) == (i == 0)
                if i:
                    assert w.direct_hint.text() in placeholder
    finally:
        w.close()
        set_language(previous)


def test_by_color_without_preparation(tmp_path):
    app = QApplication.instance() or QApplication([])
    settings = QSettings(str(tmp_path/'prefs.ini'), QSettings.IniFormat)
    previous = language()
    with patch('MapPoint.MapPointUI.languages.QSettings', return_value=settings):
        w = MainWindow()
    w.show()
    try:
        app.processEvents()
        with patch.object(QFileDialog, 'getOpenFileName', return_value=(str(DOCS/'sample.png'),'PNG')):
            w.open_btn.click()
        QTest.mouseClick(w.method, Qt.LeftButton, Qt.NoModifier, w.method.tabRect(1).center())
        app.processEvents()
        assert w.canvas.direct and w.method.currentData() == 'color'
        canvas = w.canvas
        rect = canvas.image_rect()
        pos = QPoint(round(rect.center().x()), round(rect.top()+365*rect.height()/680))
        QTest.mouseClick(canvas, Qt.LeftButton, Qt.NoModifier, pos)
        assert w._click_job.wait(20000)
        app.processEvents()
        assert w.result is not None and w.result.contours and w._full_coords_text
        assert w._worker is None and w._classic_result is None
        w.method.setCurrentIndex(0)
        w.run_btn.click()
        assert not w.method.isEnabled()
        assert w._worker.wait(20000)
        app.processEvents()
        assert w.method.isEnabled() and len(w.result.areas) >= 2
    finally:
        w.close()
        set_language(previous)
