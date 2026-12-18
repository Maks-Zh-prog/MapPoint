"""Political maps: a line splits adjacent fills even at low resolution."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import pytest
from MapPoint.pipeline import vectorize
from MapPoint.atlas import select


def sheet():
    im=Image.new('RGBA',(900,460),'#eec78d')
    ImageDraw.Draw(im).line((450,0,450,459),width=1,fill='black')
    return im


def add_text(im,xy,word,size):
    for name in ['DejaVuSans-Bold.ttf','arialbd.ttf']:
        try:
            font=ImageFont.truetype(name,size)
            break
        except OSError:
            pass
    else:
        pytest.skip('Test font unavailable')
    ImageDraw.Draw(im).text(xy,word,font=font,fill='black',anchor='mm')


@pytest.mark.parametrize('word,size',[('РОССИЯ',24),('БЕРЛИН',50),('POLAND',38),('PRAGUE',64)])
def test_words_and_one_pixel_border(word,size):
    im=sheet()
    add_text(im,(210,190),word,size)
    for detail in (450,1600):
        result=vectorize(np.array(im),max_dimension=detail,colors=2)
        labels=result.component_labels
        m=labels.shape[1]//2
        assert np.all(labels[:,:m]==labels[0,0])
        assert np.all(labels[:,m+1:]==labels[0,-1])
        assert labels[0,0]!=labels[0,-1]
        assert not result.text_mask[:,m].any()


def test_label_crossing_a_line():
    im=sheet()
    add_text(im,(450,145),'МОСКВА',24)
    a=np.array(im)
    r=vectorize(a)
    assert r.component_labels[145,395]!=r.component_labels[145,495]
    assert not r.text_mask[:,450].any()
    assert r.text_mask.any()
    assert not vectorize(a,ignore_text=False).text_mask.any()


def test_click_and_repair():
    im=sheet()
    im.putpixel((450,60),im.getpixel((0,0)))
    a=np.array(im)
    before=vectorize(a,repair=0).component_labels
    assert before[60,0]==before[60,-1]
    after=vectorize(a,repair=1).component_labels
    assert after[60,0]!=after[60,-1]
    area=select(a,200,100,detail=450,protect=True,clean=False)
    assert area.component_labels[100,700]==-1
    assert np.array_equal(a,np.asarray(im))


def test_diagonal_and_transparency():
    im=Image.new('RGBA',(900,460),'#deb8a1')
    d=ImageDraw.Draw(im)
    d.line((160,0,651,459),fill='black',width=1)
    d.rectangle((15,120,75,180),fill=(0,0,0,0))
    labels=vectorize(np.array(im),max_dimension=450,photo_mode=True).component_labels
    assert labels[100,20]!=labels[100,430] and labels[70,25]==-1


def test_map_ui():
    from PySide6.QtWidgets import QApplication
    from MapPoint.MapPointUI.main_window import MainWindow
    app=QApplication.instance() or QApplication([])
    w=MainWindow()
    w.show()
    app.processEvents()
    assert [w.method.itemData(i) for i in range(w.method.count())]==['classic','color','hatch']
    assert w.protect.isChecked() and w.ignore_text_cb.isChecked()
    w.close()


def test_small_enclave_survives_reduction():
    im=Image.new('RGBA',(600,350),'#f8db94')
    path=[(120,115),(142,100),(170,105),(165,132),(150,150),(130,140),(120,115)]
    ImageDraw.Draw(im).line(path,fill='black',width=1)
    result=vectorize(np.array(im),max_dimension=300)
    assert result.component_labels[62,72]!=result.component_labels[0,0]
