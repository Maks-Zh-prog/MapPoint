"""Language switching must not reset selection, edit history or export data."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json
import re
from unittest.mock import patch
from PIL import Image,ImageDraw
from PySide6.QtCore import QSettings,Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication,QDialog,QTextBrowser,QFileDialog,QAbstractButton,QLabel
from MapPoint.MapPointUI.main_window import MainWindow
from MapPoint.MapPointUI.languages import DOCS
from MapPoint.i18n import catalog,set_language,language
from MapPoint.MapPointExport.html_export import export_html
from MapPoint.MapPointExport.json_export import export_json


def test_catalogs():
    assert catalog('en').keys()==catalog('de').keys()
    for lang in ['en','de']:
        for source,label in catalog(lang).items():
            assert label and source.count('{}')==label.count('{}')
            assert not re.search('[а-яА-Я]',label)
    for lang in ('ru','en','de'):
        for kind in ('quick','guide'):
            assert (DOCS/f'{kind}.{lang}.md').read_text(encoding='utf-8').startswith('# ')


def test_live_switch(tmp_path):
    app=QApplication.instance() or QApplication([])
    settings=QSettings(str(tmp_path/'prefs.ini'),QSettings.IniFormat)
    im=Image.new('RGBA',(360,250),'#cef3fa')
    ImageDraw.Draw(im).rectangle((35,35,180,200),fill='#e99844')
    path=tmp_path/'map.png'
    im.save(path)
    original=language()
    with patch('MapPoint.MapPointUI.languages.QSettings',return_value=settings):
        w=MainWindow()
        w.show()
        app.processEvents()
        try:
            w.method.setCurrentIndex(1)
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'PNG')):
                w.open_image()
            w.click_select(110,110,False)
            assert w._click_job.wait(20000)
            app.processEvents()
            w.var_name_input.setText('Test_01')
            w.move_node(0,0,38,38)
            w.add_current_to_batch()
            state=(w._full_coords_text,w.collected_preview.toPlainText(),w.selected_component,w.result)
            assert state[0] and state[1]
            for lang,title,word in [('en','Quick reference','Select a region'),('ru','Памятка','Выберите область'),('de','Kurzanleitung','Gebiet auswählen')]:
                w.language_box.setCurrentIndex(w.language_box.findData(lang))
                app.processEvents()
                assert language()==lang and w.quick_button.text()==title
                assert (w._full_coords_text,w.collected_preview.toPlainText(),w.selected_component,w.result)==state
                assert w.method.currentData()=='color' and w.var_name_input.text()=='Test_01'
                if lang!='ru':
                    for wid in w.findChildren(QAbstractButton)+w.findChildren(QLabel):
                        assert not re.search('[а-яА-Я]',wid.text()),wid.text()
                for kind in ('quick','guide'):
                    w.show_help(kind)
                    app.processEvents()
                    dlg=next(d for d in w.findChildren(QDialog) if d.isVisible())
                    text=dlg.findChild(QTextBrowser).toPlainText()
                    assert len(text)>500 and ('F1' in text)
                    dlg.accept()
                    app.processEvents()
                export_html(w.result,tmp_path/'a.html',360,250)
                html=(tmp_path/'a.html').read_text(encoding='utf-8')
                assert f'lang="{lang}"' in html and word in html
                export_json(w.result,tmp_path/f'{lang}.json',360,250)
                assert (tmp_path/f'{lang}.json').read_bytes()==(tmp_path/'en.json').read_bytes()
            w.undo_merge()
            assert w._full_coords_text!=state[0]
            w.close()
            reopened=MainWindow()
            assert reopened.language_box.currentData()=='de' and reopened.open_btn.text()=='Bild öffnen'
            reopened.close()
        finally:
            w.close()
            set_language(original)
