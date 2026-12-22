"""PG-07. Simulación de un proveedor local con latencia."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import CAPTURE, Gallery, label, panel
from gallery.components.frozen_demo import rows
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QVBoxLayout, QWidget,
)
from haeppycomplements.powergrid import ColumnDef, PowerGrid

CONTROL = """QComboBox,QSpinBox {background:white;color:#163560;border:1px solid #c5d4e9;
border-radius:6px;padding:6px 10px;font-size:14px;}
QComboBox:hover,QSpinBox:focus {border-color:#6697ef;}"""
BUTTON = """QPushButton {background:white;color:#205bc4;border:1px solid #cedbee;
border-radius:6px;padding:5px 9px;font-size:15px;font-weight:600;}
QPushButton:hover {background:#eff6ff;}
QPushButton:disabled {background:#f7f9fc;color:#98a9c0;border-color:#e4eaf2;}"""
MUTED = "font-size:14px;color:#52657e;"


def columns():
    return [
        ColumnDef("id", "Código", width=104, is_key=True, summary="count"),
        ColumnDef("name", "Asesor", width=178),
        ColumnDef("region", "Regional", width=116),
        ColumnDef("company", "Empresa", width=135),
        ColumnDef("sales", "Ventas", type="number", format="$ #,##0", width=176, summary="sum"),
        ColumnDef("fee", "Comisión", type="number", format="$ #,##0", stretch=True, summary="sum"),
    ]


def records():
    result = [[*row[:4], row[5], row[7]] for row in rows()]
    names = "Valeria Mateo Paula Gabriel Isabel Martín Natalia Nicolás Sofía Samuel Daniela Esteban Camila Andrés Mariana Tomás".split()
    surnames = "Torres Moreno Arias Suárez Vélez Salazar Díaz Vargas Rojas García Ramos León Ruiz Cano Peña Gil".split()
    for i in range(len(result), 247):
        sales = (95 + i * 73 % 420) * 10000
        result.append([f"A-{101+i}", names[i % 16] + " " + surnames[i // 16],
                       ("Centro", "Sur", "Norte")[i % 3], ("Andina", "Horizonte")[i % 2],
                       sales, sales // 20])
    return result


def combo(layout, items, width):
    box = QComboBox()
    box.addItems(items)
    box.setFixedWidth(width)
    box.setStyleSheet(CONTROL)
    layout.addWidget(box)
    return box


def button(layout, text, hint, action):
    btn = QPushButton(text)
    btn.setAccessibleName(hint)
    btn.setToolTip(hint)
    btn.setStyleSheet(BUTTON)
    btn.clicked.connect(lambda checked=False: action())
    layout.addWidget(btn)
    return btn


class PreviewGrid(PowerGrid):
    source = None
    global_summary = False

    def _value_filter_values(self, col):
        return self.source._value_filter_values(col)

    def summary_value(self, key):
        if self.source is not None and self.global_summary:
            return self.source.summary_value(key)
        return super().summary_value(key)


class PagingGallery(Gallery):
    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, number):
        self.resize(1232, 844)
        self.caption.setText("Prototipo visual   ·   PG-07")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        props = QWidget()
        self.tabs.addTab(props, "Propiedades")
        options = QVBoxLayout(props)
        label(options, "Proveedor de prueba", "font-size:20px;font-weight:600;")
        label(options, "247 registros locales. El retraso simula la respuesta de la aplicación.", MUTED)
        self.fail = QCheckBox("Simular un error en la próxima solicitud")
        options.addWidget(self.fail)
        label(options, "Vuelve a Vista previa y solicita otra página o bloque para probar Reintentar.", MUTED)
        options.addStretch()
        example = QLabel("Filtra Regional por Sur y ordena Ventas. Cambia de página para comprobar el orden.\n\n"
                         "En Carga al desplazar, llega al final de la tabla para recibir otro bloque.\n"
                         "En Carga con botón, pulsa Cargar más. Compara ambos alcances del resumen.\n\n"
                         "Copiar y exportar usan las filas recibidas por la tabla.")
        example.setStyleSheet("color:#345579;font-size:15px;")
        self.tabs.addTab(example, "Ejemplo")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(16)
        outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        card = panel(layout, padding=16, style=outline)
        heading = QHBoxLayout()
        card.addLayout(heading)
        label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
        heading.addStretch()
        label(heading, "Modo", MUTED)
        self.mode = combo(heading, ["Paginación", "Carga al desplazar", "Carga con botón"], 173)
        heading.addSpacing(8)
        label(heading, "Resumen", MUTED)
        self.scope = combo(heading, ["Página actual", "Total filtrado"], 151)
        self.grid = PreviewGrid(columns(), [], summary=True, row_height=32, zebra=False,
                                tokens={"font_size": "11pt"}, frozen_count=2)
        card.addWidget(self.grid, 1)
        self.source = PowerGrid(columns(), records(), parent=page, summary=True)
        self.source.hide()
        self.grid.source = self.source
        self.scroll = self.grid.table_view.verticalScrollBar()
        foot = panel(layout, True, 13, outline)
        foot.setSpacing(7)
        self.status = label(foot, "", MUTED)
        foot.addStretch()
        self.size_label = label(foot, "Filas por página", MUTED)
        self.size = combo(foot, ["10", "25", "50", "100"], 80)
        foot.addSpacing(12)
        self.first = button(foot, "«", "Primera página", lambda: self.request(1))
        self.prev = button(foot, "‹", "Página anterior", lambda: self.request(self.page - 1))
        self.page_label = label(foot, "Página", MUTED)
        self.jump = QSpinBox()
        self.jump.setButtonSymbols(QSpinBox.NoButtons)
        self.jump.setAlignment(Qt.AlignCenter)
        self.jump.setFixedWidth(54)
        self.jump.setStyleSheet(CONTROL)
        self.jump.setAccessibleName("Ir a página")
        foot.addWidget(self.jump)
        self.pages = label(foot, "", MUTED)
        self.next = button(foot, "›", "Página siguiente", lambda: self.request(self.page + 1))
        self.last = button(foot, "»", "Última página", lambda: self.request(self.maximum))
        self.nav = (self.first, self.prev, self.page_label, self.jump, self.pages, self.next, self.last)
        self.more = button(foot, "Cargar más", "Solicitar otro bloque", self.append)
        self.retry = button(foot, "Reintentar", "Repetir la solicitud", lambda: self.request(self.target))
        self.empty = QLabel("Sin resultados", self.grid.table_view.viewport())
        self.empty.setStyleSheet("font-size:15px;color:#64748b;background:transparent;")
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.empty.hide()
        layout.setStretch(0, 1)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.deliver)
        self.fill_timer = QTimer(self)
        self.fill_timer.setSingleShot(True)
        self.fill_timer.timeout.connect(self.fill_viewport)
        self.page = self.target = 1
        self.error = self.changing = False
        self.order = None
        self.mode.currentIndexChanged.connect(self.reset)
        self.size.currentIndexChanged.connect(self.reset)
        self.scope.currentIndexChanged.connect(self.summary)
        self.grid.filtersChanged.connect(self.reset)
        self.grid.stateChanged.connect(self.check_order)
        self.scroll.valueChanged.connect(self.scrolled)
        self.scroll.rangeChanged.connect(lambda *_: self.fill_timer.start(20))
        self.jump.editingFinished.connect(self.go)
        self.reset(initial=True)

    @property
    def batch(self):
        return int(self.size.currentText())

    @property
    def lazy(self):
        return self.mode.currentIndex() != 0

    def summary(self):
        self.grid.global_summary = bool(self.scope.currentIndex())
        self.grid._update_summaries()

    def check_order(self, *_):
        if self.order != self.grid.sort_state():
            self.reset()

    def reset(self, *_, initial=False):
        self.timer.stop()
        self.changing = True
        self.order = self.grid.sort_state()
        self.source.restore_state(self.grid.save_state(True))
        self.total = self.source.visible_row_count()
        self.maximum = (self.total + self.batch - 1) // self.batch
        self.scope.setItemText(0, "Filas cargadas" if self.lazy else "Página actual")
        self.page = self.target = 1
        self.grid.set_rows([])
        self.changing = False
        self.request(1, initial or not self.total)

    def request(self, target, instant=False):
        self.target = max(1, min(target, self.maximum))
        self.error = False
        if instant:
            self.deliver()
        else:
            self.timer.start(420)
            self.render()

    def deliver(self):
        if self.fail.isChecked() and self.total:
            self.fail.setChecked(False)
            self.error = True
            self.render()
            return
        self.changing = True
        offset = 0 if self.lazy else (self.target - 1) * self.batch
        indices = self.source.proxy.source_rows()[offset:self.target * self.batch]
        position = self.scroll.value() if self.lazy and self.target > 1 else 0
        self.page = self.target
        self.grid.set_rows([self.source.model.row_object(i) for i in indices])
        self.scroll.setValue(position)
        self.changing = False
        self.render()
        self.fill_timer.start(20)

    def fill_viewport(self):
        if self.mode.currentIndex() == 1 and not self.scroll.maximum() and not self.changing:
            self.append()

    def go(self):
        if self.jump.value() != self.page and not self.timer.isActive():
            self.request(self.jump.value())

    def append(self):
        if self.page < self.maximum and not self.timer.isActive() and not self.error:
            self.request(self.page + 1)

    def scrolled(self, value):
        if (not self.changing and self.mode.currentIndex() == 1
                and value > 0 and value >= self.scroll.maximum() - 16):
            self.append()

    def render(self):
        loading = self.timer.isActive()
        available = not loading and not self.error and bool(self.total)
        count = self.grid.row_count()
        done = count >= self.total
        self.size_label.setText("Filas por bloque" if self.lazy else "Filas por página")
        for widget in self.nav:
            widget.setVisible(not self.lazy)
        self.jump.setRange(1 if self.total else 0, self.maximum)
        self.jump.setValue(self.page if self.total else 0)
        self.jump.setEnabled(available)
        self.pages.setText(f"de {self.maximum}")
        for btn in (self.first, self.prev):
            btn.setEnabled(available and self.page > 1)
        for btn in (self.next, self.last):
            btn.setEnabled(available and self.page < self.maximum)
        self.more.setVisible(self.mode.currentIndex() == 2 and not done and not self.error)
        self.more.setEnabled(available)
        self.retry.setVisible(self.error)
        self.empty.setVisible(not self.total)
        self.empty.setGeometry(self.grid.table_view.viewport().rect())
        self.status.setStyleSheet(MUTED + ("color:#b42318;" if self.error else ""))
        if self.error:
            text = "No se pudieron cargar los datos"
        elif loading:
            text = "Cargando registros…"
        elif not self.total:
            text = "0 registros"
        elif self.lazy:
            text = f"{count} de {self.total} registros cargados"
            if done:
                text += "   ·   Fin de los resultados"
        else:
            start = (self.page - 1) * self.batch + 1
            text = f"{start}–{start + count - 1} de {self.total} registros"
        self.status.setText(text)


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = PagingGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
