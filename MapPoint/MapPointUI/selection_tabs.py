"""Always-visible selection methods with stable IDs across language changes."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QTabBar


class SelectionTabs(QTabBar):
    def __init__(self):
        super().__init__()
        self.setDrawBase(False)
        self.setExpanding(False)
        self.setElideMode(Qt.ElideNone)
        self.setUsesScrollButtons(False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet("""
            QTabBar::tab {
                background: #edf4f3; color: #173d40; border: 1px solid #91afab;
                border-radius: 5px; padding: 6px 12px; margin-right: 4px;
                font-weight: 600;
            }
            QTabBar::tab:hover { background: #d3eee7; border-color: #087868; }
            QTabBar::tab:selected { background: #006659; color: white; border-color: #006659; }
            QTabBar::tab:selected:focus { border: 2px solid #eaa633; padding: 5px 11px; }
            QTabBar::tab:disabled { background: #e6e9e9; color: #657375; }
        """)
        for key, title, tip in (
            ('classic', 'Все области', 'Подготовьте области и щёлкните по нужной области.'),
            ('color', 'По цвету', 'Щёлкните по заливке, чтобы выделить связную область похожего цвета.'),
            ('hatch', 'Штриховка', 'Щёлкните внутри заштрихованной области.'),
        ):
            index = self.addTab(title)
            self.setTabData(index, key)
            self.setTabToolTip(index, tip)
        # A small color sample, legible on both light and selected tabs.
        swatch = QPixmap(32, 32)
        swatch.fill(Qt.transparent)
        with QPainter(swatch) as painter:
            for x, color in enumerate(('#e35b46', '#ffbc3d', '#47b7eb')):
                painter.fillRect(1 + 10*x, 3, 10, 26, QColor(color))
        self.setTabIcon(self.findData('color'), QIcon(swatch))

    def currentData(self):
        return self.tabData(self.currentIndex())

    def findData(self, key):
        return next((i for i in range(self.count()) if self.tabData(i) == key), -1)

    itemData = QTabBar.tabData
