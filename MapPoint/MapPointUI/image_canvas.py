"""Быстрое полотно изображения с кэшированием масштаба и выделения."""
from ..i18n import tr
import numpy as np
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QImage, QPainter, QPixmap, QColor
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import QByteArray
from PySide6.QtSvg import QSvgRenderer
from MapPointCore import SelectionLayer


class ImageCanvas(QWidget):
    seed = Signal(int,int,bool)
    moved = Signal(int,int,float,float)
    direct = False
    markers = True
    dragging_node = None
    geometry = None
    color_picked = Signal(int, int, int)
    component_clicked = Signal(int, int, int, bool)  # component_id, x, y, shift

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 220)
        self._zoom = 1.0
        self._pan = QPointF()
        self._drag = None
        self._pixels = None
        self._pick_color = False
        self._pixmap = None
        self._layer = None
        self._labels = None
        self._renderer = None
        self._selected = None
        self._image_size = None
        self._overlay_pixmap = None
        self._mask_preview = None

    def show_text_mask(self, mask):
        self._mask_preview = None
        if mask is not None and mask.any():
            h, w = mask.shape
            preview = np.zeros((h,w,4), dtype=np.uint8)
            preview[mask] = (233, 38, 129, 165)
            image = QImage(preview.data, w, h, preview.strides[0], QImage.Format_RGBA8888)
            self._mask_preview = QPixmap.fromImage(image.copy())
        self.update()

    def set_image(self, pixels, labels=None):
        rgba = np.ascontiguousarray(np.asarray(pixels, dtype=np.uint8))
        if rgba.ndim != 3 or rgba.shape[2] != 4:
            raise ValueError(tr('Ожидается изображение RGBA'))
        self._zoom = 1.0
        self._pan = QPointF()
        self._drag = None
        self._mask_preview = None
        self.geometry = None
        self._pixels = rgba
        h, w, _ = rgba.shape
        qimage = QImage(rgba.data, w, h, rgba.strides[0], QImage.Format_RGBA8888).copy()
        self._pixmap = QPixmap.fromImage(qimage)
        self._image_size = (w, h)
        self._layer = None
        self._labels = None if labels is None else np.asarray(labels)
        self._renderer = None
        self._selected = None
        self._overlay_pixmap = None
        self.update()

    def set_result(self, result, use_svg=True):
        self.geometry = result
        self.set_labels(result.component_labels)
        if use_svg:
            self._layer = SelectionLayer(result, *self._image_size)

    def set_labels(self, labels):
        self._layer = None
        self._labels = np.asarray(labels)
        self._renderer = None
        self._selected = None
        self._overlay_pixmap = None
        self.update()

    def select_id(self, cid):
        self._selected = cid
        self._rebuild_overlay()
        self.update()

    def clear_selection(self):
        self._renderer = None
        self._selected = None
        self._overlay_pixmap = None
        self.update()

    def _rebuild_overlay(self):
        self._renderer = None
        self._overlay_pixmap = None
        if self._labels is None or self._selected is None:
            self._overlay_pixmap = None
            return
        if self._layer is not None:
            data = self._layer.svg(self._selected)
            if data:
                renderer = QSvgRenderer(QByteArray(data))
                if renderer.isValid():
                    self._renderer = renderer
                    return
        mask = self._labels == self._selected
        h, w = mask.shape
        overlay = np.zeros((h, w, 4), dtype=np.uint8)
        overlay[mask] = (255, 190, 30, 115)
        overlay_img = QImage(overlay.data, w, h, overlay.strides[0], QImage.Format_RGBA8888).copy()
        self._overlay_pixmap = QPixmap.fromImage(overlay_img)

    def image_rect(self):
        if self._pixmap is None:
            return QRectF()
        w, h = self._image_size
        scale = min(self.width() / w, self.height() / h) * self._zoom
        dw, dh = w * scale, h * scale
        return QRectF((self.width() - dw) / 2 + self._pan.x(), (self.height() - dh) / 2 + self._pan.y(), dw, dh)

    def image_point(self, pos):
        rect = self.image_rect()
        if self._image_size is None or not rect.contains(pos):
            return None
        w, h = self._image_size
        x = int((pos.x() - rect.x()) * w / rect.width())
        y = int((pos.y() - rect.y()) * h / rect.height())
        return min(x, w - 1), min(y, h - 1)

    def set_color_picker(self, enabled):
        self._pick_color = bool(enabled)
        self.setCursor(Qt.CrossCursor if enabled else Qt.ArrowCursor)

    def wheelEvent(self, event):
        if self._pixmap is None or not event.angleDelta().y():
            super().wheelEvent(event)
            return
        pos = event.position()
        old = self.image_rect()
        if old.width() <= 0 or old.height() <= 0:
            return
        u = (pos.x() - old.x()) / old.width()
        v = (pos.y() - old.y()) / old.height()
        self._zoom = max(0.25, min(32.0, self._zoom * 1.2 ** (event.angleDelta().y() / 120)))
        new = self.image_rect()
        self._pan += QPointF(pos.x() - new.x() - u * new.width(), pos.y() - new.y() - v * new.height())
        self.update()
        event.accept()

    def nodes(self):
        if not self.markers or self.geometry is None or self._selected is None:
            return
        rect = self.image_rect()
        w,h = self._image_size
        t = (self.geometry.coordinate_transforms or {}).get(self._selected,{})
        scale = t.get('scale',1)
        for k,ring in enumerate(self.geometry.contours):
            if ring['component_id']!=self._selected:
                continue
            for n,(x,y) in enumerate(ring['points']):
                u = rect.left()+(x-t.get('dx',0))*rect.width()/(w*scale)
                v = rect.top()+(y-t.get('dy',0))*rect.height()/(h*scale)
                if -6<=u<=self.width()+6 and -6<=v<=self.height()+6:
                    yield k,n,QPointF(u,v)

    def mouseMoveEvent(self, event):
        if self.dragging_node:
            self.dragging_node = (*self.dragging_node[:2],event.position())
            self.update()
            return
        if self._drag is not None and event.buttons() & Qt.RightButton:
            self._pan += event.position() - self._drag
            self._drag = event.position()
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button()==Qt.LeftButton and self.dragging_node:
            k,n,_ = self.dragging_node
            self.dragging_node = None
            rect = self.image_rect()
            w,h = self._image_size
            x = (event.position().x()-rect.left())*w/rect.width()
            y = (event.position().y()-rect.top())*h/rect.height()
            self.moved.emit(k,n,max(0,min(w,x)),max(0,min(h,y)))
            self.update()
            return
        if event.button() == Qt.RightButton and self._drag is not None:
            self._drag = None
            self.setCursor(Qt.CrossCursor if self._pick_color else Qt.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.RightButton:
            self._zoom = 1.0
            self._pan = QPointF()
            self._drag = None
            self.setCursor(Qt.CrossCursor if self._pick_color else Qt.ArrowCursor)
            self.update()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton and self._pixmap is not None:
            self._drag = event.position()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        if event.button() == Qt.LeftButton and self._pick_color:
            point = self.image_point(event.position())
            if point is not None and self._pixels is not None:
                x, y = point
                r, g, b, a = map(int, self._pixels[y, x])
                if a:
                    self.color_picked.emit(r, g, b)
            event.accept()
            return
        if event.button()==Qt.LeftButton and self._pixels is not None:
            if self.markers and event.modifiers() & Qt.ControlModifier:
                distance = lambda node: (node[2]-event.position()).manhattanLength()
                node = min(self.nodes(),key=distance,default=None)
                if node and distance(node)<=11:
                    self.dragging_node = node
                return
            if self.direct:
                point = self.image_point(event.position())
                if point is not None:
                    self.seed.emit(*point,bool(event.modifiers() & Qt.ShiftModifier))
                return
        if event.button() == Qt.LeftButton and self._labels is not None:
            point = self.image_point(event.position())
            if point is not None:
                orig_x, orig_y = point
                w, h = self._image_size
                lh, lw = self._labels.shape
                lx = min(lw - 1, int(orig_x * lw / w))
                ly = min(lh - 1, int(orig_y * lh / h))
                if not self._pixels[orig_y,orig_x,3]:
                    cid = -1
                elif self._layer is not None:
                    rect = self.image_rect()
                    pos = event.position()
                    cid = self._layer.pick((pos.x()-rect.x())*w/rect.width(),
                                           (pos.y()-rect.y())*h/rect.height())
                else:
                    cid = int(self._labels[ly, lx])
                self.component_clicked.emit(cid, orig_x, orig_y, bool(event.modifiers() & Qt.ShiftModifier))
                self.update()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#252525"))
        if self._pixmap is None:
            painter.setPen(QColor("#eeeeee"))
            painter.drawText(self.rect(), Qt.AlignCenter, tr('Загрузите изображение'))
            painter.end()
            return
        target = self.image_rect()
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        painter.drawPixmap(target, self._pixmap, self._pixmap.rect())
        if self._renderer is not None:
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing, True)
            self._renderer.render(painter, target)
            painter.restore()
        elif self._overlay_pixmap is not None:
            painter.drawPixmap(target, self._overlay_pixmap, self._overlay_pixmap.rect())
            painter.setPen(QColor("#ffd166"))
            painter.drawRect(target)
        if self._mask_preview is not None:
            painter.drawPixmap(target, self._mask_preview, self._mask_preview.rect())
        painter.setRenderHint(QPainter.Antialiasing,True)
        painter.setPen(QColor('#123d53'))
        painter.setBrush(QColor('#a9f3ff'))
        for k,n,pos in self.nodes():
            if self.dragging_node and self.dragging_node[:2]==(k,n):
                painter.drawLine(pos,self.dragging_node[2])
                pos=self.dragging_node[2]
            painter.drawEllipse(pos,3,3)
        painter.end()
