import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from unittest.mock import patch
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication,QDialog,QTextBrowser
from MapPoint import __version__
from MapPoint.MapPointUI.main_window import MainWindow
from MapPoint.i18n import language,set_language


def test_license_viewer_and_upgrade(tmp_path):
    app=QApplication.instance() or QApplication([])
    current=QSettings(str(tmp_path/'new.ini'),QSettings.IniFormat)
    current.setValue('language','ru')
    previous=language()
    with patch('MapPoint.MapPointUI.languages.QSettings',return_value=current):
        w=MainWindow()
        try:
            w.show()
            app.processEvents()
            assert w.windowTitle()==f'MapPoint {__version__}'
            assert w.language_box.currentData() == 'en'
            assert current.value('language') == 'ru'
            assert [w.language_box.itemText(i) for i in range(w.language_box.count())] == ['English','RU','Deutsch']
            for lang,title in [('ru','Лицензия'),('en','License'),('de','Lizenz')]:
                w.language_box.setCurrentIndex(w.language_box.findData(lang))
                assert w.license_button.text()==title
                w.license_button.click()
                app.processEvents()
                dialog=next(d for d in w.findChildren(QDialog) if d.isVisible())
                body=dialog.findChild(QTextBrowser).toPlainText()
                assert 'Juan Gestal' in body and 'Maks-Zh-prog' in body
                assert 'MIT License' in body
                assert 'GNU LESSER GENERAL PUBLIC LICENSE' in body and 'GNU GENERAL PUBLIC LICENSE' in body
                assert 'MapPoint 2.5' in body
                dialog.accept()
                app.processEvents()
        finally:
            w.close()
            set_language(previous)


def test_fresh_language_and_thick_border(tmp_path):
    from PIL import Image, ImageDraw
    from PySide6.QtWidgets import QFileDialog
    from MapPointCore import pick
    app = QApplication.instance() or QApplication([])
    pref = QSettings(str(tmp_path/'prefs.ini'), QSettings.IniFormat)
    source = tmp_path/'border.png'
    im = Image.new("RGB",(300,140),"#efc056")
    ImageDraw.Draw(im).rectangle((130,0,169,139),fill="black")
    im.save(source)
    old = language()
    with patch('MapPoint.MapPointUI.languages.QSettings',return_value=pref):
        w = MainWindow()
        try:
            assert w.language_box.currentData() == 'en' and w.open_btn.text() == 'Open image'
            assert w.exclude_black.isChecked() and w.exclude_black.text() == 'Exclude black'
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(source),'PNG')):
                w.open_btn.click()
            for exclude in (True,False):
                w.exclude_black.setChecked(exclude)
                w.run_btn.click()
                assert w._worker.wait(15000)
                app.processEvents()
                assert (pick(w.result,150,60) is None) == exclude
                assert len(w.result.areas) == (2 if exclude else 3)
            w.language_box.setCurrentIndex(w.language_box.findData('ru'))
            w.close()
            w = MainWindow()
            assert w.language_box.currentData() == 'ru'
            assert w.exclude_black.text() == 'Исключать чёрный'
        finally:
            w.close()
            set_language(old)


def test_language_menu_order_and_persistence(tmp_path):
    app = QApplication.instance() or QApplication([])
    path = str(tmp_path / 'preferences.ini')
    previous = language()
    try:
        for initial, chosen in [('en','ru'), ('ru','de'), ('de','en'), ('en','en')]:
            prefs = QSettings(path, QSettings.IniFormat)
            with patch('MapPoint.MapPointUI.languages.QSettings', return_value=prefs) as settings:
                window = MainWindow()
                try:
                    settings.assert_called_once_with('MapPoint','MapPoint')
                    box = window.language_box
                    assert [(box.itemText(i),box.itemData(i)) for i in range(box.count())] == [
                        ('English','en'),('RU','ru'),('Deutsch','de')]
                    assert box.currentData() == initial
                    box.setCurrentIndex(box.findData(chosen))
                    app.processEvents()
                    assert language() == chosen
                    prefs.sync()
                    assert prefs.value('preferredLanguage') == chosen
                finally:
                    window.close()
        prefs.setValue('preferredLanguage', 'unknown')
        with patch('MapPoint.MapPointUI.languages.QSettings', return_value=prefs):
            window = MainWindow()
            assert window.language_box.currentData() == 'en'
            window.close()
    finally:
        set_language(previous)
