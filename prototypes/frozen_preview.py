"""PG-05. Prototipo visual aislado con dos ventanas sobre el mismo modelo."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, panel, label, CAPTURE
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def columns():
    def money(key, title, width=158):
        return ColumnDef(key, title, type="number", format="$ #,##0", width=width, summary="sum")

    return [
        ColumnDef("id", "Código", width=110, is_key=True, summary="count"),
        ColumnDef("name", "Asesor", width=185),
        ColumnDef("region", "Regional", width=132),
        ColumnDef("company", "Empresa", width=141),
        money("goal", "Meta"),
        money("sales", "Ventas"),
        ColumnDef("ratio", "Cumplimiento", width=152, type="number", format="0.00 %"),
        money("fee", "Comisión", 156),
        money("bonus", "Bono", 135),
        money("adjustment", "Ajuste", 133),
        money("net", "Total a pagar", 165),
    ]


def rows():
    records = [
        ("Ana López", "Norte", "Andina", 3000000, 3450000, 80000, 0),
        ("Juan Ruiz", "Sur", "Horizonte", 4000000, 3400000, 0, -15000),
        ("Luis Díaz", "Centro", "Andina", 2500000, 1800000, 0, -10000),
        ("María Pérez", "Norte", "Andina", 5000000, 5000000, 120000, 0),
        ("Diana Gil", "Sur", "Andina", 3000000, 2400000, 0, 0),
        ("Carlos Ríos", "Centro", "Horizonte", 4000000, 2600000, 0, 15000),
        ("Laura Mejía", "Norte", "Horizonte", 3000000, 2750000, 0, 0),
        ("Pedro Silva", "Norte", "Andina", 2000000, 2100000, 50000, 0),
        ("Sofía Castro", "Norte", "Horizonte", 2500000, 2900000, 80000, 0),
        ("Rosa Luna", "Sur", "Andina", 2000000, 2350000, 50000, 0),
        ("Jorge Peña", "Centro", "Andina", 3000000, 3450000, 90000, 0),
        ("Sara Vélez", "Sur", "Horizonte", 4000000, 3780000, 0, 0),
    ]
    result = []
    for code, (name, area, company, goal, sales, bonus, delta) in enumerate(records, 101):
        fee = sales // 20
        result.append([f"A-{code}", name, area, company, goal, sales, sales / goal,
                       fee, bonus, delta, fee + bonus + delta])
    return result


class MenuGrid(PowerGrid):
    """Modelo completo para los menús, la selección de columnas y Excel."""
    def _options_anchor(self, width):
        return self.preview.grid._options_anchor(width)

    def _open_value_filter(self, col):
        p = self.preview
        header = (p.fixed if self.column_keys()[col] in p.frozen else p.grid).header
        self._options_popup = self.build_value_filter_menu(col)
        self._options_popup.popup(header.mapToGlobal(
            QPoint(header.sectionViewportPosition(col), header.height())))

    def build_column_menu(self, col):
        menu = super().build_column_menu(col)
        p = self.preview
        count = p.visible_keys().index(self.column_keys()[col]) + 1
        menu.addSeparator()
        freeze = menu.addAction("Congelar hasta esta columna")
        freeze.setEnabled(count <= p.limit())
        freeze.triggered.connect(lambda: p.choice.setCurrentIndex(count))
        release = menu.addAction("Descongelar columnas")
        release.setEnabled(bool(p.frozen))
        release.triggered.connect(lambda: p.choice.setCurrentIndex(0))
        return menu


class FrozenGallery(Gallery):
    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, number):
        self.caption.setText("Prototipo visual   ·   PG-05")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        self.tabs.addTab(QLabel("Clic derecho en un encabezado para congelar o descongelar."), "Propiedades")
        self.tabs.addTab(QLabel("Pulsa Final para consultar el pago sin perder de vista al asesor."), "Ejemplo")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(16)
        outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        card = panel(layout, padding=16, style=outline)
        heading = QHBoxLayout()
        card.addLayout(heading)
        label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
        heading.addStretch()
        label(heading, "Columnas fijas", "font-size:14px;color:#52657e;")
        self.choice = QComboBox()
        self.choice.addItems(["Ninguna", "Primera columna", "Primeras 2 columnas", "Primeras 3 columnas"])
        self.choice.setCurrentIndex(2)
        self.choice.setStyleSheet("QComboBox{min-width:155px;padding:7px 12px;color:#163560;"
                                  "background:white;border:1px solid #c5d4e9;border-radius:6px;}")
        heading.addWidget(self.choice)
        body = QHBoxLayout()
        body.setSpacing(0)
        card.addLayout(body, 1)
        self.grid, self.fixed, self.master = [
            cls(columns(), rows(), summary=True, row_height=41, zebra=False,
                tokens={"font_size": "11pt"}, context_menu=False)
            for cls in (PowerGrid, PowerGrid, MenuGrid)]
        self.master.preview = self
        self.master.setParent(page)
        self.master.hide()
        self.line = QFrame()
        self.line.setFixedWidth(2)
        self.line.setStyleSheet("background:#6a9df6;")
        body.addWidget(self.fixed)
        body.addWidget(self.line)
        body.addWidget(self.grid, 1)
        left, right = self.fixed.table_view, self.grid.table_view
        right.setModel(self.master.proxy)
        left.setModel(self.master.proxy)
        left.setSelectionModel(right.selectionModel())
        self.fixed.header.options_button.hide()
        left.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for view in (left, right):
            view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
            view.horizontalHeader().setSectionsMovable(True)
            view.horizontalHeader().setFirstSectionMovable(True)
            view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        left.horizontalScrollBar().setStyleSheet("QScrollBar:horizontal {background:white;}"
                                                 "QScrollBar::handle:horizontal {background:white;}")
        left.verticalScrollBar().valueChanged.connect(right.verticalScrollBar().setValue)
        right.verticalScrollBar().valueChanged.connect(left.verticalScrollBar().setValue)
        self.grid.header.optionsClicked.disconnect(self.grid.show_options_menu)
        self.grid.header.optionsClicked.connect(self.master.show_options_menu)
        for pane in (self.fixed, self.grid):
            hdr = pane.header
            hdr.sortRequested.disconnect(pane._on_header_clicked)
            hdr.sortRequested.connect(self.master._on_header_clicked)
            hdr.contextRequested.disconnect(pane._show_column_menu)
            hdr.contextRequested.connect(self.master._show_column_menu)
            hdr.sectionMoved.connect(self.reorder)
            hdr.sectionResized.connect(self.resize_column)
            pane.filtersChanged.connect(lambda g=pane: self.forward_filters(g))
        controls = panel(layout, True, 13, outline)
        self.status = label(controls, "", "color:#52657e;font-size:14px;")
        controls.addStretch()
        self.bar = right.horizontalScrollBar()
        for title, action in [("←  Inicio", lambda: self.bar.setValue(0)),
                              ("Final  →", lambda: self.bar.setValue(self.bar.maximum()))]:
            btn = QPushButton(title)
            btn.setStyleSheet("QPushButton{background:white;color:#205bc4;padding:6px 13px;"
                              "border:1px solid #cedbee;border-radius:6px;}"
                              "QPushButton:hover{background:#eff6ff;}")
            btn.clicked.connect(action)
            controls.addWidget(btn)
        layout.setStretch(0, 1)
        self.frozen = set()
        self.updating = False
        self.master.stateChanged.connect(self.refresh)
        self.master.filtersChanged.connect(self.sync)
        self.fixed.header.sectionResized.connect(self.fit_left)
        self.choice.currentIndexChanged.connect(self.freeze)
        self.freeze(2)
        QTimer.singleShot(0, self.refresh)
        QTimer.singleShot(60, lambda: self.bar.setValue(0))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "frozen"):
            QTimer.singleShot(0, self.check_space)

    def check_space(self):
        count = self.update_choices()
        if count != len(self.frozen):
            self.freeze(count)

    def fit_left(self, *_):
        self.fixed.setFixedWidth(self.fixed.header.length())

    def visible_keys(self):
        return [k for k in self.master.visual_order() if self.master.column_visible(k)]

    def limit(self):
        room = self.fixed.width() + self.grid.width() - 160
        keys = self.visible_keys()
        for i, key in enumerate(keys[:-1]):
            room -= self.master.column_width(key)
            if room < 0:
                return i
        return max(0, len(keys) - 1)

    def reorder(self, *_):
        if self.updating:
            return
        order = [k for g in (self.fixed, self.grid) for k in g.visual_order()
                 if g.column_visible(k)]
        with self.master.silent_state():
            for pos, key in enumerate(order):
                self.master.move_column(key, pos)
        self.update_choices()

    def resize_column(self, col, old, width):
        if not self.updating and width > 0:
            self.master.set_column_width(self.master.column_keys()[col], width)
            QTimer.singleShot(0, self.check_space)

    def update_choices(self):
        limit = self.limit()
        self.choice.blockSignals(True)
        count = min(limit, max(0, self.choice.currentIndex()))
        while self.choice.count() > limit + 1:
            self.choice.removeItem(self.choice.count() - 1)
        while self.choice.count() <= limit:
            n = self.choice.count()
            self.choice.addItem("Primera columna" if n == 1 else f"Primeras {n} columnas")
        self.choice.setCurrentIndex(count)
        self.choice.blockSignals(False)
        return count

    def refresh(self):
        self.freeze(self.update_choices())

    def freeze(self, count):
        self.updating = True
        self.frozen = set(self.visible_keys()[:count])
        self.fixed.setVisible(count > 0)
        self.line.setVisible(count > 0)
        for pos, key in enumerate(self.master.visual_order()):
            for grid in (self.fixed, self.grid):
                grid.move_column(key, pos)
                grid.set_column_visible(key, self.master.column_visible(key) and
                                        (key in self.frozen) == (grid is self.fixed))
                if grid.column_visible(key):
                    grid.set_column_width(key, self.master.column_width(key))
        for pane in (self.fixed, self.grid):
            pane.set_filters_visible(self.master.filters_visible())
            pane.set_summary_visible(self.master.summary_visible())
        self.fit_left()
        self.updating = False
        self.sync()

    def forward_filters(self, pane):
        changes = {k: pane.filter_of(k) for k in self.visible_keys() if pane.column_visible(k)
                   and self.master.filter_of(k) != pane.filter_of(k)}
        for key, values in changes.items():
            self.master.set_filter(key, *values)

    def sync(self):
        sort = self.master.sort_state()
        count = len(self.frozen)
        for pane in (self.fixed, self.grid):
            pane.header.set_sort(self.master.column_keys().index(sort[0]) if sort else -1,
                                 bool(sort and sort[1] == "desc"))
            for i, key in enumerate(self.master.column_keys()):
                op, text = self.master.filter_of(key)
                editor = pane.header.editor(i)
                if pane.filter_of(key) != (op, text):
                    editor.set_operator(op)
                    editor.set_text(text)
                summary = self.master.summary_op(key)
                if summary:
                    pane._summary_bar.set_cell(i, summary, self.master.summary_value(key))
        frozen = "1 columna fija" if count == 1 else f"{count} columnas fijas"
        self.status.setText(f"{self.master.visible_row_count()} de {self.master.row_count()} registros"
                            f"     ·     {frozen}     ·     {len(self.visible_keys())-count} desplazables")


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = FrozenGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
