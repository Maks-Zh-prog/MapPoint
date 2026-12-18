"""Desktop smoke test for the all-regions workflow at reduced resolution."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from unittest.mock import patch
from PIL import Image,ImageDraw,ImageFont
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from MapPoint.MapPointUI.main_window import MainWindow


def test_all_regions_clicks_do_not_leak(tmp_path):
    app=QApplication.instance() or QApplication([])
    path=tmp_path/'map.png'
    im=Image.new('RGBA',(900,480),'#f8cb71')
    draw=ImageDraw.Draw(im)
    for x in range(900):
        if x!=455:
            draw.point((x,round(210+.09*x)),fill='#ac925a')
    try:
        font=ImageFont.truetype('DejaVuSerif.ttf',32)
    except OSError:
        font=ImageFont.load_default()
    draw.text((420,125),'KINGDOM OF POLAND',font=font,anchor='mm',fill='#332516')
    im.save(path)
    window=MainWindow()
    window.show()
    app.processEvents()
    try:
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'PNG')):
            window.open_btn.click()
        window.method.setCurrentIndex(window.method.findData("classic"))
        window.colors.setValue(27)
        window.max_dim_spin.setValue(450)
        window.ignore_colors=[(255,255,255)]
        window.run_btn.click()
        assert window._worker.wait(15000)
        app.processEvents()
        assert window.result is not None,window.status.text()
        c=window.canvas
        def choose(x,y):
            rect=c.image_rect()
            point=QPoint(round(rect.left()+rect.width()*x/900),round(rect.top()+rect.height()*y/480))
            QTest.mouseClick(c,Qt.LeftButton,Qt.NoModifier,point)
            app.processEvents()
            assert window.selected_component is not None
            return window.selected_component
        top=choose(100,50)
        assert choose(420,125)==top
        assert choose(420,395)!=top
        assert not any(r['is_hole'] for r in window.result.contours if r['component_id']==top)
    finally:
        window.close()
