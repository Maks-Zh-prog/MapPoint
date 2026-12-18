import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import math
import json
from unittest.mock import patch
import numpy as np
from PIL import Image,ImageDraw
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt,QPoint
from MapPoint.MapPointUI.main_window import MainWindow
from MapPoint.atlas import select
from MapPoint.MapPointExport.json_export import export_json
from MapPoint.MapPointExport.javascript_export import javascript_text
from MapPoint.MapPointExport.svg_export import export_svg


def picture():
    im=Image.new('RGBA',(480,280),'white')
    d=ImageDraw.Draw(im)
    d.rectangle((40,30,200,215),fill='#bf7020')
    d.rectangle((112,105,138,132),fill=(0,0,0,0))
    d.rectangle((320,30,449,210),fill='#bf7020')
    return im


def test_color_and_spacing(tmp_path):
    rgba=np.asarray(picture())
    r=select(rgba,80,55,spacing=16,clean=False)
    assert r.component_labels[100,350]==-1
    assert len(r.contours)==2 and sum(c['is_hole'] for c in r.contours)==1
    for ring in r.contours:
        p=ring['points']
        assert all(math.dist(a,b)<=16.002 for a,b in zip(p,p[1:]+p[:1]))
    export_json(r,tmp_path/'a.json',480,280)
    export_svg(r,tmp_path/'a.svg',480,280)
    assert 'evenodd' in (tmp_path/'a.svg').read_text()
    assert len(json.loads((tmp_path/'a.json').read_text())['contours'])==2
    assert '"isHole": true' in javascript_text(r,480,280)


def test_field_and_city():
    im=Image.new('RGBA',(480,280),'white')
    d=ImageDraw.Draw(im)
    d.rectangle((30,30,220,225),outline='black',width=3)
    d.rectangle((218,30,430,225),outline='black',width=3)
    d.rectangle((218,90,220,94),fill='white')
    for mode in ('field','city'):
        a=select(np.asarray(im),100,140,mode)
        assert a.component_labels[70,80]==0
        if mode=='field':
            assert a.component_labels[70,340]==-1


def test_gui_direct(tmp_path):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'sample.png'
    picture().save(path)
    original=path.read_bytes()
    w=MainWindow()
    w.show()
    app.processEvents()
    try:
        w.method.setCurrentIndex(w.method.findData('color'))
        w.spacing.setValue(20)
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'PNG')):
            w.open_btn.click()
        app.processEvents()
        c=w.canvas
        rect=c.image_rect()
        def click(x,y,mod=Qt.NoModifier):
            pt=QPoint(round(rect.left()+rect.width()*x/480),round(rect.top()+rect.height()*y/280))
            QTest.mouseClick(c,Qt.LeftButton,mod,pt)
            assert w._click_job.wait(10000)
            app.processEvents()
            assert w._click_job is None and w.result is not None, w.status.text()
        click(85,65)
        assert len(w.result.contours)==2
        click(370,135,Qt.ShiftModifier)
        assert len(w.result.contours)==3
        w.undo_merge()
        assert len(w.result.contours)==2
        k,n,v=next(c.nodes())
        before=w._full_coords_text
        dst=v.toPoint()+QPoint(13,17)
        QTest.mousePress(c,Qt.LeftButton,Qt.ControlModifier,v.toPoint())
        QTest.mouseMove(c,dst)
        QTest.mouseRelease(c,Qt.LeftButton,Qt.ControlModifier,dst)
        app.processEvents()
        assert w._full_coords_text!=before
        assert (next(c.nodes())[2]-dst).manhattanLength()<1
        w.undo_merge()
        assert w._full_coords_text==before
        click(125,115)
        assert w._full_coords_text==before and path.read_bytes()==original
    finally:
        w.close()
