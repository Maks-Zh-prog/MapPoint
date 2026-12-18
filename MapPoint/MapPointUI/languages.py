"""Translate the current window without reconstructing the map or any edits."""
from ..resources import DOCS, NOTICES

from PySide6.QtCore import QLibraryInfo, QSettings, QTranslator, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QAbstractButton, QComboBox,
    QDialog, QDoubleSpinBox, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
    QSpinBox, QTextBrowser, QVBoxLayout, QMessageBox, QWidget)

from ..i18n import DEFAULT_LANGUAGE, LANGUAGES, language, set_language, tr


class LanguageControls:
    def add_languages(self, row):
        self.language_label = QLabel('Язык')
        self.language_box = QComboBox()
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_label.setBuddy(self.language_box)
        self.quick_button = QPushButton('Памятка')
        self.guide_button = QPushButton('Руководство')
        self.quick_button.clicked.connect(lambda: self.show_help('quick'))
        self.guide_button.clicked.connect(lambda: self.show_help('guide'))
        self.license_button = QPushButton('Лицензия')
        self.license_button.clicked.connect(lambda: self.show_help('license'))
        self.help_key = QShortcut(QKeySequence('F1'), self)
        self.help_key.activated.connect(lambda: self.show_help('quick'))
        for widget in (self.language_label, self.language_box, self.quick_button, self.guide_button, self.license_button):
            row.addWidget(widget)

    def bind_languages(self):
        # Record only program labels, never user inputs, paths or map data.
        self._localized = []
        def bind(source, setter):
            if source and any('А' <= c <= 'я' or c in 'ёЁ' for c in source):
                self._localized.append((source, setter))
        for widget in self.centralWidget().findChildren(QLabel)+self.centralWidget().findChildren(QAbstractButton):
            if widget not in (self.status,self.points_count_label,self.ignore_colors_label):
                bind(widget.text(), widget.setText)
        for widget in self.centralWidget().findChildren(QLineEdit)+self.centralWidget().findChildren(QPlainTextEdit):
            bind(widget.placeholderText(), widget.setPlaceholderText)
        for widget in self.centralWidget().findChildren(QSpinBox)+self.centralWidget().findChildren(QDoubleSpinBox):
            bind(widget.prefix(), widget.setPrefix)
            bind(widget.specialValueText(), widget.setSpecialValueText)
        for widget in self.centralWidget().findChildren(QWidget):
            bind(widget.toolTip(), widget.setToolTip)
        for index in range(self.method.count()):
            bind(self.method.itemText(index),lambda text,i=index: self.method.setItemText(i,text))
        self.settings = QSettings('MapPoint','MapPoint')
        # Earlier builds also wrote defaults and imported legacy settings into
        # "language". Keep those untouched and persist only explicit choices.
        code = self.settings.value('preferredLanguage', DEFAULT_LANGUAGE)
        if not isinstance(code, str) or code not in LANGUAGES:
            code = DEFAULT_LANGUAGE
        self.language_box.setCurrentIndex(self.language_box.findData(code))
        self.language_box.currentIndexChanged.connect(self.apply_language)
        self.apply_language()

    def apply_language(self, index=None):
        code = self.language_box.currentData()
        set_language(code)
        if index is not None:
            self.settings.setValue('preferredLanguage',code)
        app = QApplication.instance()
        old = getattr(app,'_mappoint_qt',None)
        if old is not None:
            app.removeTranslator(old)
        qt = QTranslator()
        if code!='en' and qt.load('qtbase_'+code,QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(qt)
        app._mappoint_qt = qt
        for source,setter in self._localized:
            value = tr(source)
            if value == source and source.endswith(' '):
                value = tr(source.rstrip())+' '
            setter(value)
        self.method.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.ignore_colors_label.setText(tr('Исключаемые цвета: ')+
            (', '.join('#%02X%02X%02X'%c for c in self.ignore_colors) or tr('нет')))
        self.points_count_label.setText(tr('Точек: 0'))
        self.update_coords_preview()
        if self.selected_component is not None:
            hint = self.points_count_label.text()
        elif self.image_data is None:
            hint = tr('Загрузите изображение')
        elif self.canvas.direct:
            hint = tr('Загрузите изображение и щёлкните внутри объекта. Shift + ЛКМ добавляет участок.')
        elif self.result is not None:
            hint = tr('Нажмите на объект для получения координат.')
        else:
            hint = tr('Подготовьте области и щёлкните по нужной области.')
        self.status.setText(hint)
        self.canvas.update()

    def show_help(self, kind):
        title = tr({'quick':'Памятка','guide':'Руководство','license':'Лицензия'}[kind])
        try:
            content = (DOCS / f'{kind}.{language()}.md').read_text(encoding='utf-8')
            if kind=='license':
                content += '\n\n---\n\n' + NOTICES.read_text(encoding='utf-8')
                for filename in ("LGPL-3.0.txt", "GPL-3.0.txt", "SOURCES.txt"):
                    content += "\n\n---\n\n## " + filename + "\n\n```\n" + (NOTICES.parent/"LICENSES"/filename).read_text(encoding="utf-8") + "\n```\n"
        except OSError as exc:
            QMessageBox.warning(self,tr('Не удалось открыть памятку'),str(exc))
            return
        dialog = QDialog(self)
        dialog.setAttribute(Qt.WA_DeleteOnClose)
        dialog.setWindowTitle('MapPoint · '+title)
        dialog.resize(720,580)
        layout = QVBoxLayout(dialog)
        view = QTextBrowser()
        view.document().setDocumentMargin(18)
        if kind == 'license':
            view.setSearchPaths([str(NOTICES.parent)])
            view.setOpenExternalLinks(True)
        view.setMarkdown(content)
        layout.addWidget(view)
        close = QPushButton(tr('Закрыть'))
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.open()
