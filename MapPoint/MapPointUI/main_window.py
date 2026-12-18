"""Главное окно: загрузка, фоновая векторизация больших карт, двухпроходный фильтр текста и экспорт."""
from .. import __version__
from ..i18n import tr
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QLabel, QPushButton, QFileDialog,
    QVBoxLayout, QHBoxLayout, QSpinBox, QDoubleSpinBox, QMessageBox,
    QComboBox, QPlainTextEdit, QLineEdit, QRadioButton, QButtonGroup,
    QApplication, QScrollArea, QSplitter, QFrame, QCheckBox, QColorDialog
)
from PySide6.QtCore import Qt, QEvent, QTimer, QThread, Signal
from .image_canvas import ImageCanvas
from MapPointCore import (
    load_image, vectorize, select, export_svg, export_json, export_javascript,
    export_html, format_coordinates, transform_contours, transform_point, merge_components,
)
from PySide6.QtGui import QShortcut, QKeySequence


class VectorizeWorker(QThread):
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(self, pixels, colors, tolerance, ignore_text, max_glyph_area, max_dimension, ignore_colors=None, ignore_color_tolerance=24.0,
                 single_letters=True, photo_mode=False, svg_text_already_removed=False, protect=True, repair=1, exclude_black=True):
        super().__init__()
        self.protect = protect
        self.exclude_black = exclude_black
        self.repair = repair
        self.pixels = pixels
        self.single_letters = single_letters
        self.photo_mode = photo_mode
        self.svg_text_already_removed = svg_text_already_removed
        self.colors = colors
        self.tolerance = tolerance
        self.ignore_text = ignore_text
        self.max_glyph_area = max_glyph_area
        self.max_dimension = max_dimension
        self.ignore_colors = list(ignore_colors or [])
        self.ignore_color_tolerance = ignore_color_tolerance

    def run(self):
        try:
            res = vectorize(
                self.pixels,protect=self.protect,repair=self.repair,exclude_black=self.exclude_black,
                colors=self.colors,
                single_letters=self.single_letters,
                photo_mode=self.photo_mode,
                svg_text_already_removed=self.svg_text_already_removed,
                min_area=1,
                tolerance=self.tolerance,
                ignore_text=self.ignore_text,
                max_glyph_area=self.max_glyph_area,
                max_dimension=self.max_dimension,
                ignore_rgb=self.ignore_colors or None,
                ignore_color_tolerance=self.ignore_color_tolerance,
            )
            self.finished_ok.emit(res)
        except Exception as exc:
            self.failed.emit(str(exc))


class ClickWorker(QThread):
    def __init__(self, pixels, x, y, options):
        super().__init__()
        self.pixels, self.x, self.y, self.options = pixels, x, y, options
        self.output = None
        self.error = ''

    def run(self):
        try:
            self.output = select(self.pixels,self.x,self.y,**self.options)
        except Exception as exc:
            self.error = str(exc)


from .languages import LanguageControls
from .selection_tabs import SelectionTabs


class MainWindow(LanguageControls, QMainWindow):
    """Desktop GUI: загрузка карты, двухпроходное удаление букв, выбор кликом и экспорт координат."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"MapPoint {__version__}")
        available = self.screen().availableGeometry()
        self.resize(min(1340, available.width()-20), min(800, available.height()-48))
        self.image_data = None
        self.result = None
        self.selected_component = None
        self._full_coords_text = ""
        self._worker = None
        self._undo_snapshot = None
        self._merge_undo = []
        self.ignore_colors = []

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(6,5,6,5)
        root.setSpacing(4)
        self.tool_scroll = QScrollArea()
        self.tool_scroll.setFrameShape(QFrame.NoFrame)
        self.tool_scroll.setWidgetResizable(True)
        self.tools = QWidget()
        layout = QVBoxLayout(self.tools)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(4)
        self.tool_scroll.setWidget(self.tools)
        root.addWidget(self.tool_scroll)

        # Верхняя панель инструментов
        bar = QHBoxLayout()
        self.open_btn = QPushButton("Загрузить изображение")
        self.run_btn = QPushButton("Подготовить области")
        self.svg_btn = QPushButton("Экспорт SVG")
        self.json_btn = QPushButton("Экспорт JSON")
        self.js_btn = QPushButton("Экспорт JS")
        self.html_btn = QPushButton("Экспорт HTML")

        self.colors = QSpinBox()
        self.colors.setRange(2, 64)
        self.colors.setValue(16)

        self.tolerance = QDoubleSpinBox()
        self.tolerance.setRange(0, 10)
        self.tolerance.setSingleStep(.2)
        self.tolerance.setValue(.8)

        self.max_dim_spin = QSpinBox()
        self.max_dim_spin.setRange(400, 8000)
        self.max_dim_spin.setSingleStep(200)
        self.max_dim_spin.setValue(1600)
        self.max_dim_spin.setToolTip(
            "Максимальный рабочий размер длинной стороны карты при обработке (ускоряет большие карты в 5-15 раз; "
            "координаты автоматически пересчитываются в исходный размер изображения)."
        )

        self.ignore_text_cb = QCheckBox("Игнорировать текст")
        self.ignore_text_cb.setChecked(True)
        self.ignore_text_cb.setToolTip(
            "Двухпроходный режим: сначала находит буквы на исходной карте и стирает их в фон, "
            "затем строит контуры областей без текстовых дыр."
        )

        self.max_glyph_area = QSpinBox()
        self.max_glyph_area.setRange(10, 3000)
        self.max_glyph_area.setSingleStep(10)
        self.max_glyph_area.setValue(240)
        self.max_glyph_area.setToolTip("Ориентир площади буквы в пикселях. Для крупных надписей увеличьте значение.")
        self.singles_cb = QCheckBox("Одиночные буквы P, R, L, I")
        self.singles_cb.setChecked(True)
        self.singles_cb.setToolTip("Отключите, если фильтр убирает короткие линии карты вместе с буквами.")
        self.ignore_text_cb.toggled.connect(self.singles_cb.setEnabled)
        self.mask_cb = QCheckBox("Маска текста")
        self.mask_cb.setToolTip("Розовым отмечены пиксели маски первого прохода. Исходная карта не меняется.")
        self.mask_cb.toggled.connect(self.update_mask)
        self.photo_cb = QCheckBox("Фото / шумный скан")
        self.photo_cb.setToolTip("Сглаживает шум и объединяет пятна меньше 24 рабочих пикселей. Мелкие детали могут исчезнуть.")
        self.svg_layer_cb = QCheckBox("Временный SVG для выделения")
        self.svg_layer_cb.setChecked(True)
        self.svg_layer_cb.setToolTip("Контур выбранной области рисуется в памяти поверх оригинала. Снимите для попиксельной подсветки.")
        self.svg_layer_cb.toggled.connect(self.refresh_selection_layer)

        header = QHBoxLayout()
        self.add_languages(header)
        header.addStretch()
        for button in (self.svg_btn,self.json_btn,self.js_btn,self.html_btn):
            header.addWidget(button)
        layout.addLayout(header)
        selection = QHBoxLayout()
        selection.setSpacing(10)
        self.method = SelectionTabs()
        self.method_label = QLabel("Выделение")
        self.method_label.setBuddy(self.method)
        self.direct_hint = QLabel()
        for widget in (self.open_btn, self.method_label, self.method,
                       self.run_btn, self.direct_hint):
            selection.addWidget(widget)
        selection.addStretch()
        layout.addLayout(selection)

        self.colors_label = QLabel("Цвета:")
        for widget in (self.colors_label, self.colors, QLabel("Допуск:"), self.tolerance,
                       QLabel("Масштаб (px):"), self.max_dim_spin):
            bar.addWidget(widget)
        self.more = QCheckBox("Настройки")
        self.more.setToolTip("Показать настройки текста, преобразования координат и исключаемых цветов")
        self.coords_toggle = QCheckBox("Координаты")
        self.coords_toggle.setChecked(True)
        self.full_btn = QPushButton("F11")
        self.full_btn.setToolTip("На весь экран · Esc для выхода")
        self.full_btn.setFixedWidth(54)
        self.extra = QWidget()
        advanced = QVBoxLayout(self.extra)
        advanced.setContentsMargins(0,0,0,0)
        advanced.setSpacing(4)
        analysis = QHBoxLayout()
        for option in (self.ignore_text_cb, self.singles_cb, QLabel("Площадь буквы:"), self.max_glyph_area,
                       self.photo_cb, self.svg_layer_cb, self.mask_cb):
            analysis.addWidget(option)
        analysis.addStretch()
        advanced.addLayout(analysis)

        def spin(title,low,high,value, target=bar):
            box = QSpinBox()
            box.setRange(low,high)
            box.setPrefix(title+' ')
            box.setValue(value)
            target.addWidget(box)
            return box
        self.rgb = spin('Разница RGB',0,255,36)
        self.repair = spin('Ремонт',0,12,1)
        self.gap = spin('Разрывы',0,24,11)
        self.protect = QCheckBox('Чёрные границы')
        self.protect.setChecked(True)
        self.protect.setToolTip('Сохранять границы при уменьшении карты. В режиме «Все области» учитываются и тонкие линии, которые темнее заливки по обе стороны.')
        bar.addWidget(self.protect)
        self.exclude_black = QCheckBox('Исключать чёрный')
        self.exclude_black.setChecked(True)
        self.exclude_black.setToolTip('Границы разделяют области, но сами не выделяются и не экспортируются. После изменения повторите анализ.')
        bar.addWidget(self.exclude_black)
        self.repair.setToolTip('Радиус закрытия мелких разрывов в рабочих пикселях. 0 отключает ремонт.')
        self.spacing = spin('Макс. шаг',0,2000,0, selection)
        self.spacing.setSpecialValueText('Только вершины')
        self.spacing.setToolTip('Максимальный шаг точек на прямых, в пикселях оригинала. 0 — только вершины.')
        self.show_nodes = QCheckBox('Точки')
        self.show_nodes.setChecked(True)
        bar.addWidget(self.show_nodes)
        self.show_nodes.setToolTip('Ctrl + ЛКМ · переместить точку')
        bar.addStretch()
        header.addWidget(self.full_btn)
        for option in (self.more, self.coords_toggle):
            bar.addWidget(option)
        layout.addLayout(bar)
        self.tolerance.setToolTip('Упрощение контура. Меньше допуск — больше точек. Повторите выделение.')
        self._click_job = None
        self._classic_result = None

        # Дополнительные инструменты координат и исключаемых цветов
        tools_row = QHBoxLayout()
        self.dx_spin = QDoubleSpinBox(); self.dx_spin.setRange(-100000, 100000); self.dx_spin.setDecimals(2); self.dx_spin.setPrefix("X: ")
        self.dy_spin = QDoubleSpinBox(); self.dy_spin.setRange(-100000, 100000); self.dy_spin.setDecimals(2); self.dy_spin.setPrefix("Y: ")
        self.scale_spin = QDoubleSpinBox(); self.scale_spin.setRange(0.01, 100.0); self.scale_spin.setDecimals(3); self.scale_spin.setSingleStep(0.1); self.scale_spin.setValue(1.0); self.scale_spin.setPrefix("Масштаб: ")
        self.transform_selected_btn = QPushButton("Применить к выбранной")
        self.transform_all_btn = QPushButton("Применить ко всем")
        self.undo_transform_btn = QPushButton("Отменить преобразование")
        self.ignore_color_btn = QPushButton("Добавить цвет для игнорирования…")
        self.pick_color_btn = QPushButton("Пипетка: игнорировать цвет")
        self.pick_color_btn.setCheckable(True)
        self.ignore_tolerance = QSpinBox()
        self.ignore_tolerance.setRange(0, 100)
        self.ignore_tolerance.setValue(24)
        self.ignore_tolerance.setPrefix("Допуск RGB: ")
        self.remove_ignore_color_btn = QPushButton("Убрать последний")
        self.ignore_colors_label = QLabel("Исключаемые цвета: нет")
        for widget in (self.dx_spin, self.dy_spin, self.scale_spin, self.transform_selected_btn, self.transform_all_btn, self.undo_transform_btn):
            tools_row.addWidget(widget)
        advanced.addLayout(tools_row)
        colors_row = QHBoxLayout(); colors_row.addWidget(self.ignore_color_btn); colors_row.addWidget(self.pick_color_btn); colors_row.addWidget(self.ignore_tolerance); colors_row.addWidget(self.remove_ignore_color_btn); colors_row.addWidget(self.ignore_colors_label, 1)
        advanced.addLayout(colors_row)

        # Основная рабочая область: слева полотно карты, справа панель координат
        layout.addWidget(self.extra)
        self.more.toggled.connect(self.extra.setVisible)
        self.more.setChecked(self.height() >= 760 and self.width() >= 1200)
        self.extra.setVisible(self.more.isChecked())
        layout = root
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        self.canvas = ImageCanvas()
        splitter.addWidget(self.canvas)

        side_panel = QFrame()
        side_panel.setFrameShape(QFrame.StyledPanel)
        side_panel.setMinimumWidth(340)

        side_layout = QVBoxLayout(side_panel)

        title_lbl = QLabel("<b>Координаты выбранной области</b>")
        side_layout.addWidget(title_lbl)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Переменная / ID:"))
        self.var_name_input = QLineEdit("province_1")
        self.var_name_input.setPlaceholderText("Например: moscow_region")
        name_row.addWidget(self.var_name_input)
        side_layout.addLayout(name_row)

        mode_row = QHBoxLayout()
        self.mode_group = QButtonGroup(self)
        self.radio_contour = QRadioButton("Контур (вершины)")
        self.radio_pixels = QRadioButton("Попиксельно (вся область)")
        self.radio_contour.setChecked(True)
        self.mode_group.addButton(self.radio_contour)
        self.mode_group.addButton(self.radio_pixels)
        mode_row.addWidget(self.radio_contour)
        mode_row.addWidget(self.radio_pixels)
        side_layout.addLayout(mode_row)

        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel("Формат:"))
        self.format_combo = QComboBox()
        self.format_combo.addItem("JavaScript [[x, y], ...]", "js_array")
        self.format_combo.addItem("JavaScript [{x, y}, ...]", "js_objects")
        self.format_combo.addItem("Python [(x, y), ...]", "python_list")
        self.format_combo.addItem("JSON", "json")
        self.format_combo.addItem("SVG points (x,y ...)", "svg_points")
        self.format_combo.addItem("CSV (x,y)", "csv")
        fmt_row.addWidget(self.format_combo)
        side_layout.addLayout(fmt_row)

        self.coords_preview = QPlainTextEdit()
        self.coords_preview.setReadOnly(True)
        self.classic_instructions = (
            "1. Загрузите карту\n"
            "2. Нажмите «Подготовить области»\n"
            "3. Кликните по нужной провинции — здесь появятся её координаты"
        )
        side_layout.addWidget(self.coords_preview, 1)

        self.points_count_label = QLabel("Точек: 0")
        side_layout.addWidget(self.points_count_label)

        actions_row = QHBoxLayout()
        self.copy_btn = QPushButton("Копировать координаты")
        self.save_coords_btn = QPushButton("Сохранить в файл...")
        actions_row.addWidget(self.copy_btn)
        actions_row.addWidget(self.save_coords_btn)
        side_layout.addLayout(actions_row)

        side_layout.addWidget(QLabel("<b>Сборник выбранных провинций (сессия):</b>"))
        self.collected_preview = QPlainTextEdit()
        self.collected_preview.setReadOnly(True)
        self.collected_preview.setMaximumHeight(130)
        self.collected_preview.setPlaceholderText("Нажмите «Добавить в список», чтобы накапливать провинции подряд...")
        side_layout.addWidget(self.collected_preview)

        batch_row = QHBoxLayout()
        self.add_to_batch_btn = QPushButton("Добавить в список")
        self.copy_batch_btn = QPushButton("Копировать всё")
        self.clear_batch_btn = QPushButton("Очистить")
        batch_row.addWidget(self.add_to_batch_btn)
        batch_row.addWidget(self.copy_batch_btn)
        batch_row.addWidget(self.clear_batch_btn)
        side_layout.addLayout(batch_row)

        self.side = QScrollArea()
        self.side.setFrameShape(QFrame.NoFrame)
        self.side.setWidgetResizable(True)
        self.side.setMinimumWidth(340)
        self.side.setMaximumWidth(480)
        self.side.setWidget(side_panel)
        splitter.addWidget(self.side)
        splitter.setSizes([self.width()-380,380])
        self.coords_toggle.toggled.connect(self.side.setVisible)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 0)
        layout.addWidget(splitter, 1)

        self.status = QLabel("Загрузите карту, затем нажмите «Подготовить области» и щёлкните по нужной провинции.")
        self.status.setWordWrap(True)
        self.ignore_colors_label.setWordWrap(True)
        self.shortcuts_hint = QLabel("ЛКМ — выбрать   •   Shift + ЛКМ — объединить области   •   Ctrl + Z — отменить   •   Колесо — масштаб   •   ПКМ — двигать карту   •   F1 — помощь")
        self.shortcuts_hint.setWordWrap(True)
        self.shortcuts_hint.setAlignment(Qt.AlignCenter)
        self.shortcuts_hint.setStyleSheet("QLabel { background: #153139; color: #e2fff5; padding: 5px 8px; border-radius: 4px; }")
        self.shortcuts_hint.setToolTip("Сначала выберите область. Удерживая Shift, щёлкните по соседней. Чтобы переместить вершину, включите точки и перетащите её с Ctrl.")
        layout.addWidget(self.shortcuts_hint)
        layout.addWidget(self.status)

        self.open_btn.clicked.connect(self.open_image)
        self.run_btn.clicked.connect(self.run_vectorization)
        self.svg_btn.clicked.connect(self.save_svg)
        self.json_btn.clicked.connect(self.save_json)
        self.js_btn.clicked.connect(self.save_javascript)
        self.html_btn.clicked.connect(self.save_html)
        self.canvas.seed.connect(self.click_select)
        self.canvas.moved.connect(self.move_node)
        self.method.currentChanged.connect(self.method_changed)
        self.show_nodes.toggled.connect(self.toggle_nodes)
        self.method_changed()
        self.canvas.component_clicked.connect(self.select_component)
        self.merge_shortcut = QShortcut(QKeySequence("Ctrl+Z"), self)
        self.merge_shortcut.activated.connect(self.undo_merge)
        self.pick_color_btn.toggled.connect(self.canvas.set_color_picker)
        self.canvas.color_picked.connect(self.add_picked_color)

        self.var_name_input.textChanged.connect(self.update_coords_preview)
        self.radio_contour.toggled.connect(self.update_coords_preview)
        self.format_combo.currentIndexChanged.connect(self.update_coords_preview)
        self.copy_btn.clicked.connect(self.copy_coords_to_clipboard)
        self.save_coords_btn.clicked.connect(self.save_coords_to_file)
        self.add_to_batch_btn.clicked.connect(self.add_current_to_batch)
        self.copy_batch_btn.clicked.connect(self.copy_batch_to_clipboard)
        self.clear_batch_btn.clicked.connect(self.clear_batch)
        self.transform_selected_btn.clicked.connect(self.transform_selected)
        self.transform_all_btn.clicked.connect(self.transform_all)
        self.undo_transform_btn.clicked.connect(self.undo_transform)
        self.ignore_color_btn.clicked.connect(self.add_ignore_color)
        self.remove_ignore_color_btn.clicked.connect(self.remove_ignore_color)
        self.bind_languages()
        self.full_btn.clicked.connect(self.toggle_screen)
        self.full_key = QShortcut(QKeySequence("F11"),self)
        self.full_key.activated.connect(self.toggle_screen)
        self.exit_key = QShortcut(QKeySequence("Esc"),self)
        self.exit_key.activated.connect(self.leave_screen)
        self.tools.installEventFilter(self)
        self.fit_tools()
        self.exclude_black.toggled.connect(self.black_option_changed)

    def toggle_screen(self):
        if self.isFullScreen():
            self.leave_screen()
        else:
            self._was_maximized = self.isMaximized()
            self.showFullScreen()

    def leave_screen(self):
        if self.isFullScreen():
            if getattr(self,"_was_maximized",False):
                self.showMaximized()
            else:
                self.showNormal()

    def eventFilter(self, obj, event):
        if obj is getattr(self,"tools",None) and event.type()==QEvent.LayoutRequest:
            self.fit_tools()
        return super().eventFilter(obj,event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self,"tools"):
            self.fit_tools()

    def fit_tools(self):
        # Size in Qt logical pixels, allowing for translations and system fonts.
        hint = self.tools.minimumSizeHint()
        width = self.centralWidget().width()-12
        height = self.tools.sizeHint().height()
        if hint.width()>width:
            height += self.tool_scroll.horizontalScrollBar().sizeHint().height()
        self.tool_scroll.setFixedHeight(min(height, max(90, self.height()//3)))

    def black_option_changed(self):
        if self.image_data is not None and not self.canvas.direct:
            self.status.setText(tr('Повторите подготовку областей, чтобы применить настройку.'))

    def update_method_hint(self):
        if self.canvas.direct:
            self.direct_hint.setText(tr('Щёлкните по нужному цвету на карте.')
                                     if self.method.currentData() == 'color'
                                     else tr('Щёлкните внутри заштрихованной области.'))
            instructions = self.direct_hint.text() + '\n' + tr('Здесь появятся координаты контура. Shift + ЛКМ добавляет соседнюю область.')
        else:
            instructions = tr(self.classic_instructions)
        self.coords_preview.setPlaceholderText(instructions)

    def method_changed(self):
        mode = self.method.currentData()
        self.canvas.direct = mode!='classic'
        self.run_btn.setVisible(not self.canvas.direct)
        self.colors_label.setVisible(not self.canvas.direct)
        self.colors.setVisible(not self.canvas.direct)
        self.direct_hint.setVisible(self.canvas.direct)
        self.update_method_hint()
        self.spacing.setVisible(self.canvas.direct)
        self.rgb.setVisible(mode=='color')
        self.repair.setVisible(mode!='hatch')
        self.gap.setVisible(mode=='hatch')
        self.protect.setVisible(mode!='hatch')
        if mode=='classic' and self.result is not self._classic_result:
            self.result = self._classic_result
            self.selected_component = None
            self._merge_undo.clear()
            self._undo_snapshot = None
            self.coords_preview.clear()
            self._full_coords_text = ''
            self.points_count_label.setText(tr('Точек: 0'))
            if self.result is not None:
                self.refresh_selection_layer()
            elif self.image_data is not None:
                self.canvas.set_image(self.image_data.pixels)
            self.update_mask()
        self.status.setText(self.selection_prompt())

    def selection_prompt(self):
        if self.image_data is None:
            return tr('Загрузите изображение')
        if self.canvas.direct:
            return self.direct_hint.text()
        if self._classic_result is not None:
            return tr('Нажмите на объект для получения координат.')
        return tr('Подготовьте области и щёлкните по нужной области.')

    def toggle_nodes(self, checked):
        self.canvas.markers = checked
        self.canvas.update()

    def move_node(self,k,n,x,y):
        from dataclasses import replace
        if self._click_job or self.result is None or self.selected_component is None:
            return
        cid = self.selected_component
        t = (self.result.coordinate_transforms or {}).get(cid,{})
        rings = self.result.contours.copy()
        pts = list(rings[k]['points'])
        pts[n] = tuple(round(v,2) for v in transform_point((x,y),**t))
        if len(set(pts))<3:
            return
        rings[k] = dict(rings[k],points=pts)
        self.remember_selection()
        self.result = replace(self.result,contours=rings)
        self.result.edited = True
        if not self.canvas.direct:
            self._classic_result = self.result
        self._undo_snapshot = None
        self.refresh_selection_layer()
        self.update_coords_preview()
        self.status.setText(tr('Вершина перемещена. Ctrl+Z — отмена. Маска пикселей остаётся исходной.'))

    def remember_selection(self):
        if self.result is not None and self.selected_component is not None:
            self._merge_undo.append((self.result,self.selected_component))
            self._merge_undo = self._merge_undo[-5:]

    def click_select(self,x,y,shift):
        if self._click_job or self.image_data is None:
            return
        union = None
        if shift and self.result is not None and self.selected_component is not None:
            if getattr(self.result,'edited',False) or self.result.coordinate_transforms:
                self.status.setText(tr('Объединяйте участки до перемещения точек и преобразования координат.'))
                return
            from PIL import Image
            mask = self.result.component_labels==self.selected_component
            union = Image.fromarray(mask).resize((self.image_data.width,self.image_data.height),Image.Resampling.NEAREST)
        opts = dict(spacing=self.spacing.value(),mode=self.method.currentData(),rgb=self.rgb.value(),gap=self.gap.value(),
                    protect=self.protect.isChecked(),repair=self.repair.value(),
                    exclude_black=self.exclude_black.isChecked(),
                    tolerance=self.tolerance.value(),detail=self.max_dim_spin.value(),
                    clean=self.ignore_text_cb.isChecked() and not self.image_data.svg_text_removed,
                    singles=self.singles_cb.isChecked(),glyph=self.max_glyph_area.value(),
                    smooth=self.photo_cb.isChecked(),ignored=self.ignore_colors.copy(),
                    ignore_tol=self.ignore_tolerance.value(),union=union)
        self._click_job = ClickWorker(self.image_data.pixels,x,y,opts)
        self._click_job.finished.connect(self.click_done)
        self.centralWidget().setEnabled(False)
        self.status.setText(tr('Ищу границу и расставляю точки…'))
        self._click_job.start()

    def click_done(self):
        job,self._click_job = self._click_job,None
        self.centralWidget().setEnabled(True)
        if job.output is None:
            self.status.setText(job.error)
            return
        self.remember_selection()
        self.result = job.output
        self._undo_snapshot = None
        self.canvas.set_result(self.result,self.svg_layer_cb.isChecked())
        self.update_mask()
        self.select_component(0,job.x,job.y)

    def closeEvent(self,event):
        if self._click_job or (self._worker and self._worker.isRunning()):
            self.status.setText(tr('Дождитесь окончания обработки перед закрытием.'))
            event.ignore()
            return
        super().closeEvent(event)

    def update_mask(self):
        mask = self.result.text_mask if self.mask_cb.isChecked() and self.result is not None else None
        self.canvas.show_text_mask(mask)

    def refresh_selection_layer(self):
        if self.result is not None:
            self.canvas.set_result(self.result, self.svg_layer_cb.isChecked())
            if self.selected_component is not None:
                self.canvas.select_id(self.selected_component)

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr('Открыть изображение'), "",
            tr('Изображения')+" (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.svg)")
        if not path:
            return
        try:
            self.image_data = load_image(path)
            self._classic_result = None
            self.result = None
            self.selected_component = None
            self._undo_snapshot = None
            self._merge_undo.clear()
            self._full_coords_text = ""
            self.coords_preview.clear()
            self.points_count_label.setText(tr('Точек: 0'))
            auto_glyph = max(240, min(1500, int((self.image_data.width * self.image_data.height) * 0.0003)))
            self.max_glyph_area.setValue(auto_glyph)
            self.canvas.set_image(self.image_data.pixels)
            self.status.setText(
                f"{self.image_data.width} × {self.image_data.height}. "
                + (self.selection_prompt() if self.canvas.direct else tr('Нажмите «Подготовить области».')))
        except Exception as exc:
            QMessageBox.critical(self, tr('Ошибка загрузки'), str(exc))

    def run_vectorization(self):
        if self.image_data is None:
            QMessageBox.information(self, tr('Нет изображения'), tr('Сначала загрузите изображение.'))
            return
        if self._worker is not None and self._worker.isRunning():
            return

        self.method.setEnabled(False)
        self.exclude_black.setEnabled(False)
        self.run_btn.setEnabled(False)
        self.open_btn.setEnabled(False)
        self.status.setText(tr('Идёт обработка (Проход 1: поиск и удаление букв -> Проход 2: векторизация областей)...'))

        self._worker = VectorizeWorker(
            pixels=self.image_data.pixels,protect=self.protect.isChecked(),repair=self.repair.value(),
            exclude_black=self.exclude_black.isChecked(),
            single_letters=self.singles_cb.isChecked(),
            photo_mode=self.photo_cb.isChecked(),
            svg_text_already_removed=self.image_data.svg_text_removed,
            colors=int(self.colors.value()),
            tolerance=float(self.tolerance.value()),
            ignore_text=self.ignore_text_cb.isChecked(),
            max_glyph_area=int(self.max_glyph_area.value()),
            max_dimension=int(self.max_dim_spin.value()),
            ignore_colors=self.ignore_colors,
            ignore_color_tolerance=self.ignore_tolerance.value(),
        )
        self._worker.finished_ok.connect(self._on_vectorize_done)
        self._worker.failed.connect(self._on_vectorize_error)
        self._worker.start()

    def _on_vectorize_done(self, res):
        self.method.setEnabled(True)
        self.exclude_black.setEnabled(True)
        self.run_btn.setEnabled(True)
        self.open_btn.setEnabled(True)
        self.result = res
        self._classic_result = res
        self._merge_undo.clear()
        self.selected_component = None
        self._undo_snapshot = None
        self._full_coords_text = ""
        self.coords_preview.clear()
        self.points_count_label.setText(tr('Точек: 0'))
        self.refresh_selection_layer()
        self.update_mask()
        scale_info = ""
        if getattr(res, "scale_factor", 1.0) < 0.999:
            scale_info = tr(' (рабочий масштаб {}%, координаты в 100%)', int(round(res.scale_factor * 100)))
        self.status.setText(
            tr('Готово! Областей: {}{}. Фрагментов текста: {}. Щёлкните по провинции, чтобы выделить её и получить координаты.', len(self.result.areas), scale_info, len(res.text_regions or [])))

    def _on_vectorize_error(self, err_msg):
        self.method.setEnabled(True)
        self.exclude_black.setEnabled(True)
        self.run_btn.setEnabled(True)
        self.open_btn.setEnabled(True)
        QMessageBox.critical(self, tr('Ошибка обработки'), err_msg)
        self.status.setText(tr('Ошибка при обработке изображения.'))

    def undo_merge(self):
        if self._click_job or not self._merge_undo:
            return
        self.result, cid = self._merge_undo.pop()
        self._undo_snapshot = None
        self.canvas.set_result(self.result, self.svg_layer_cb.isChecked())
        self.select_component(cid, 0, 0)
        self.update_mask()
        self.status.setText(tr('Последняя правка отменена.'))

    def select_component(self, component_id, x, y, shift=False):
        if self.result is None:
            return
        if component_id < 0:
            self.canvas.select_id(self.selected_component)
            return
        if shift and self.selected_component is not None and component_id != self.selected_component:
            if getattr(self.result,'edited',False):
                self.status.setText(tr('Объединяйте участки до перемещения точек.'))
                return
            target = self.selected_component
            try:
                merged = merge_components(self.result, target, component_id)
            except ValueError as exc:
                self.canvas.select_id(target)
                self.status.setText(str(exc))
                return
            self._merge_undo.append((self.result, target))
            self._merge_undo = self._merge_undo[-5:]
            self._undo_snapshot = None
            self.result = merged
            component_id = target
            self.canvas.set_result(merged, self.svg_layer_cb.isChecked())
        self.selected_component = component_id
        self.canvas.select_id(component_id)
        if not self.canvas.direct:
            self._classic_result = self.result
        current_name = self.var_name_input.text().strip()
        if not current_name or current_name.startswith("province_"):
            self.var_name_input.blockSignals(True)
            self.var_name_input.setText(f"province_{component_id + 1}")
            self.var_name_input.blockSignals(False)

        self.update_coords_preview()

        if 0 <= component_id < len(self.result.areas):
            area = self.result.areas[component_id]
            self.status.setText(
                tr('Выбрана область №{} — {} пикс. (клик: {}, {}). Координаты готовы к копированию.', component_id + 1, area, x, y))
        else:
            self.status.setText(tr('Выбрана область ID {} (клик: {}, {}).', component_id, x, y))

    def update_coords_preview(self):
        if self.result is None or self.selected_component is None:
            return
        mode = "pixels" if self.radio_pixels.isChecked() else "contour"
        fmt = self.format_combo.currentData()
        var_name = self.var_name_input.text().strip() or f"province_{self.selected_component + 1}"

        text, count = format_coordinates(
            self.result,
            component_id=self.selected_component,
            mode=mode,
            fmt=fmt,
            var_name=var_name,
        )
        self._full_coords_text = text
        self.points_count_label.setText(tr('Точек: {}', count))

        preview_limit = 15000
        if len(text) > preview_limit:
            self.coords_preview.setPlainText(
                text[:preview_limit]
                + tr('\n\n... [Показаны первые {} символов из {}. Всего точек: {}. При нажатии «Копировать» скопируются ВСЕ точки]', preview_limit, len(text), count)
            )
        else:
            self.coords_preview.setPlainText(text)

    def copy_coords_to_clipboard(self):
        if not self._full_coords_text:
            self.status.setText(tr('Сначала кликните по области на карте.'))
            return
        QApplication.clipboard().setText(self._full_coords_text)
        self.copy_btn.setText(tr('Скопировано!'))
        self.status.setText(tr('Скопировано в буфер обмена ({}).', self.points_count_label.text()))
        QTimer.singleShot(1500, lambda: self.copy_btn.setText(tr('Копировать координаты')))

    def save_coords_to_file(self):
        if not self._full_coords_text:
            return
        fmt = self.format_combo.currentData()
        ext_map = {
            "js_array": "js",
            "js_objects": "js",
            "python_list": "py",
            "json": "json",
            "svg_points": "txt",
            "csv": "csv",
        }
        ext = ext_map.get(fmt, "txt")
        var_name = self.var_name_input.text().strip() or "province"
        path, _ = QFileDialog.getSaveFileName(
            self, tr('Сохранить координаты области'), f"{var_name}.{ext}",
            tr('Код и данные')+f" (*.{ext} *.txt);;"+tr('Все файлы')+" (*)"
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(self._full_coords_text)
            except OSError as exc:
                QMessageBox.critical(self,tr('Не удалось сохранить файл'),str(exc))
                return
            self.status.setText(tr('Координаты сохранены: {}', path))

    def add_current_to_batch(self):
        if not self._full_coords_text:
            return
        existing = self.collected_preview.toPlainText()
        addition = self._full_coords_text.strip()
        if existing:
            self.collected_preview.setPlainText(existing + "\n" + addition)
        else:
            self.collected_preview.setPlainText(addition)
        self.status.setText(tr('Область добавлена в общий список сессии.'))

    def copy_batch_to_clipboard(self):
        text = self.collected_preview.toPlainText()
        if not text:
            return
        QApplication.clipboard().setText(text)
        self.copy_batch_btn.setText(tr('Скопировано!'))
        QTimer.singleShot(1500, lambda: self.copy_batch_btn.setText(tr('Копировать весь список')))

    def clear_batch(self):
        self.collected_preview.clear()
        self.status.setText(tr('Список сессии очищен.'))

    def _apply_transform(self, component_id=None):
        if self.result is None:
            QMessageBox.information(self, tr('Нет данных'), tr('Сначала подготовьте области.'))
            return
        if component_id is not None and self.selected_component is None:
            QMessageBox.information(self, tr('Нет выбора'), tr('Сначала выберите область на карте.'))
            return
        dx, dy, scale = self.dx_spin.value(), self.dy_spin.value(), self.scale_spin.value()
        if dx == 0 and dy == 0 and scale == 1:
            return
        if self._undo_snapshot is None:
            import copy
            self._undo_snapshot = (copy.deepcopy(self.result.contours), copy.deepcopy(getattr(self.result, "coordinate_transforms", {}) or {}))
        self._merge_undo.clear()
        self.result.contours = transform_contours(self.result.contours, dx, dy, scale, component_id=component_id)
        transforms = getattr(self.result, "coordinate_transforms", None) or {}
        ids = {int(c["component_id"]) for c in self.result.contours}
        if component_id is not None:
            ids = {int(component_id)}
        for cid in ids:
            old = transforms.get(cid, {"dx": 0.0, "dy": 0.0, "scale": 1.0, "origin": (0.0, 0.0)})
            # Составляем преобразования в том же порядке: прежнее, затем новое.
            transforms[cid] = {
                "dx": old["dx"] * scale + dx,
                "dy": old["dy"] * scale + dy,
                "scale": old["scale"] * scale,
                "origin": (0.0, 0.0),
            }
        self.result.coordinate_transforms = transforms
        self.update_coords_preview()
        self.status.setText(tr('Преобразование применено к ') + (tr('выбранной области.') if component_id is not None else tr('всем областям.')))

    def transform_selected(self):
        if self.selected_component is None:
            QMessageBox.information(self, tr('Нет выбора'), tr('Сначала выберите область на карте.'))
            return
        self._apply_transform(self.selected_component)

    def transform_all(self):
        self._apply_transform(None)

    def undo_transform(self):
        if self.result is None or self._undo_snapshot is None:
            return
        self.result.contours, self.result.coordinate_transforms = self._undo_snapshot
        self._undo_snapshot = None
        self.update_coords_preview()
        self.status.setText(tr('Последнее преобразование отменено.'))

    def add_ignore_color(self):
        color = QColorDialog.getColor(parent=self, title=tr('Выберите цвет, который не должен считаться границей'))
        if not color.isValid():
            return
        self.add_picked_color(color.red(), color.green(), color.blue())

    def add_picked_color(self, r, g, b):
        rgb = (r, g, b)
        if rgb not in self.ignore_colors:
            self.ignore_colors.append(rgb)
        self.ignore_colors_label.setText(tr('Исключаемые цвета: ') + ", ".join("#%02X%02X%02X" % c for c in self.ignore_colors))
        self.status.setText(self.selection_prompt() if self.canvas.direct else tr('Цвет добавлен. Нажмите «Подготовить области», чтобы применить его при анализе.'))

    def remove_ignore_color(self):
        if self.ignore_colors:
            self.ignore_colors.pop()
        shown = ", ".join("#%02X%02X%02X" % c for c in self.ignore_colors) if self.ignore_colors else tr('нет')
        self.ignore_colors_label.setText(tr('Исключаемые цвета: ') + shown)
        self.status.setText(tr('Последний цвет удалён. Повторно подготовьте области для применения.'))

    def save_svg(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('Сохранить SVG'), "vectorized.svg", "SVG (*.svg)")
        if path:
            try:
                export_svg(self.result, path, self.image_data.width, self.image_data.height)
            except OSError as exc:
                QMessageBox.critical(self,tr('Не удалось сохранить файл'),str(exc))
                return
            self.status.setText(tr('Сохранено: {}', path))

    def save_json(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('Сохранить JSON'), "vectorized.json", "JSON (*.json)")
        if path:
            try:
                export_json(self.result, path, self.image_data.width, self.image_data.height)
            except OSError as exc:
                QMessageBox.critical(self,tr('Не удалось сохранить файл'),str(exc))
                return
            self.status.setText(tr('Сохранено: {}', path))

    def save_javascript(self):
        if self.result is None:
            return
        default_name = "selected_contour.js" if self.selected_component is not None else "MapPoint_points.js"
        path, _ = QFileDialog.getSaveFileName(
            self, tr('Сохранить координаты для JavaScript'), default_name,
            "JavaScript (*.js)")
        if path:
            try:
                export_javascript(
                    self.result, path, self.image_data.width, self.image_data.height,
                    component_id=self.selected_component)
                scope = (tr('область ID {}', self.selected_component)
                         if self.selected_component is not None else tr('все области'))
                self.status.setText(tr('JavaScript экспортирован ({}): {}', scope, path))
            except Exception as exc:
                QMessageBox.critical(self, tr('Ошибка экспорта JS'), str(exc))

    def save_html(self):
        if self.result is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('Сохранить карту HTML'), "map.html", "HTML (*.html)")
        if path:
            try:
                export_html(self.result, path, self.image_data.width, self.image_data.height)
                self.status.setText(tr('Сохранено: {}', path))
            except Exception as exc:
                QMessageBox.critical(self, tr('Ошибка экспорта HTML'), str(exc))
