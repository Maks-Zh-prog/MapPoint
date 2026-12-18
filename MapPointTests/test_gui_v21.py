"""Run with QT_QPA_PLATFORM=offscreen to exercise Qt without a monitor."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from unittest.mock import patch
from PIL import Image, ImageDraw
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QPoint
from MapPoint.MapPointUI.main_window import MainWindow


def test_png_workflow(tmp_path):
    app = QApplication.instance() or QApplication([])
    img = Image.new('RGBA',(480,260),'#bcdfac')
    draw = ImageDraw.Draw(img)
    draw.rectangle((240,0,479,259),fill='#78aed6')
    draw.rectangle((238,0,241,259), fill='black')
    draw.rectangle((80,70,169,134),fill='#d7996b')
    draw.rectangle((90,175,92,198), fill='black')
    path = tmp_path / 'map.png'
    img.save(path)
    original = path.read_bytes()
    w = MainWindow()
    w.show()
    app.processEvents()
    try:
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'PNG')):
            w.open_btn.click()
        c = w.canvas
        w.run_btn.click()
        assert w._worker.wait(15000)
        app.processEvents()
        assert w.result is not None
        rect = c.image_rect()

        def pos(x,y):
            return QPoint(round(rect.left()+rect.width()*x/480),
                          round(rect.top()+rect.height()*y/260))

        QTest.mouseClick(c,Qt.LeftButton,Qt.NoModifier,pos(91,185))
        app.processEvents()
        left = w.selected_component
        assert left==w.result.component_labels[35,45]
        assert c._renderer.isValid() and w._full_coords_text
        # The real enclave must stay unpainted in the SVG overlay.
        rendered = c.grab().toImage()
        assert rendered.pixelColor(pos(120,100)).name()=='#d7996b'
        assert rendered.pixelColor(pos(30,30)).name()!='#bcdfac'
        w.mask_cb.click()
        assert c._mask_preview is not None
        w.mask_cb.click()
        assert c._mask_preview is None
        w.svg_layer_cb.click()
        assert c._renderer is None and c._overlay_pixmap is not None
        w.svg_layer_cb.click()
        assert c._renderer.isValid()
        QTest.mouseClick(c,Qt.LeftButton,Qt.ShiftModifier,pos(350,20))
        assert c._layer.pick(350,20)==left
        assert c._layer.pick(240,20)==left
        assert w.result.component_labels[20,240]==left
        w.undo_merge()
        assert c._layer.pick(350,20)!=left
        assert w.result.component_labels[20,240]==-1
        w.pick_color_btn.click()
        QTest.mouseClick(c,Qt.LeftButton,Qt.NoModifier,pos(30,30))
        assert w.ignore_colors[-1]==(188,223,172)
        assert path.read_bytes()==original and list(tmp_path.iterdir())==[path]
    finally:
        w.close()
        app.processEvents()


def test_hint_switches_language():
    app=QApplication.instance() or QApplication([])
    w=MainWindow()
    old=w.language_box.currentIndex()
    try:
        for i,word,tip in [(0,'merge regions','vertex'),(1,'объединить','вершину'),(2,'Verbinden','Punkte')]:
            w.language_box.setCurrentIndex(i)
            assert word in w.shortcuts_hint.text()
            assert tip in w.shortcuts_hint.toolTip()
    finally:
        w.language_box.setCurrentIndex(old)
        w.close()
