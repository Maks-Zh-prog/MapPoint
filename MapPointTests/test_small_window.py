import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from unittest.mock import patch
from PySide6.QtCore import QSettings,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from MapPoint.MapPointUI.main_window import MainWindow


def test_small_window(tmp_path):
    app=QApplication.instance() or QApplication([])
    settings=QSettings(str(tmp_path/'prefs.ini'),QSettings.IniFormat)
    with patch('MapPoint.MapPointUI.languages.QSettings',return_value=settings):
        w=MainWindow()
    def settle():
        for _ in range(5):
            app.processEvents()
    assert w.width()<=w.screen().availableGeometry().width()
    assert w.height()<=w.screen().availableGeometry().height()
    w.show()
    try:
        for width,height in [(1260,620),(1000,660),(1000,620)]:
            w.resize(width,height)
            for lang in range(3):
                w.language_box.setCurrentIndex(lang)
                for mode in range(3):
                    w.method.setCurrentIndex(mode)
                    for expanded in (False,True):
                        w.more.setChecked(expanded)
                        settle()
                        assert w.width()==width and w.height()==height
                        assert w.extra.isVisible()==expanded
                        assert w.open_btn.isVisible() and w.run_btn.isVisible()==(mode==0)
                        assert w.canvas.width()>=500 and w.canvas.height()>=300
                        for scroll in (w.side,w.tool_scroll):
                            view=scroll.viewport()
                            assert scroll.widget().width()<=view.width()+scroll.horizontalScrollBar().maximum()
                            assert scroll.widget().height()<=view.height()+scroll.verticalScrollBar().maximum()
        before=w.canvas.width()
        w.coords_toggle.click()
        settle()
        assert not w.side.isVisible() and w.canvas.width()>before
        w.coords_toggle.click()
        settle()
        assert w.side.isVisible()
        w.full_btn.click()
        settle()
        assert w.isFullScreen()
        QTest.keyClick(w,Qt.Key_Escape)
        settle()
        assert not w.isFullScreen()
        QTest.keyClick(w,Qt.Key_F11)
        settle()
        assert w.isFullScreen()
        QTest.keyClick(w,Qt.Key_F11)
        settle()
        assert not w.isFullScreen()
    finally:
        w.close()
