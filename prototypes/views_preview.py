"""PG-03. Demostración visual con vistas temporales en memoria."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, panel, label, CAPTURE
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QInputDialog, QMessageBox, QMenu, QScrollArea,
)
from haeppycomplements.powergrid import ColumnDef, PowerGrid

ROWS = [
    ["Ana López", "Norte", 3000000, 3450000, 172500],
    ["Juan Ruiz", "Sur", 4000000, 3400000, 170000],
    ["Luis Díaz", "Centro", 2500000, 1800000, 90000],
    ["María Pérez", "Norte", 5000000, 5000000, 250000],
    ["Diana Gil", "Sur", 3000000, 2400000, 120000],
    ["Carlos Ríos", "Centro", 4000000, 2600000, 130000],
    ["Laura Mejía", "Norte", 3000000, 2750000, 137500],
    ["Pedro Silva", "Norte", 2000000, 2100000, 105000],
    ["Sofía Castro", "Norte", 2500000, 2900000, 145000],
]
CSS = """
QPushButton { background:white; color:#244061; border:1px solid #cbd8ea;
              border-radius:6px; padding:7px 13px; }
QPushButton:hover { background:#f1f6ff; }
QPushButton:checked { background:#eaf2ff; color:#1854cb; border:1px solid #5090fa; }
QPushButton:disabled { color:#8998ad; background:#f5f7fa; }
QPushButton#primary { background:#2563eb; color:white; border-color:#2563eb; }
QPushButton#primary:hover { background:#174ac6; }
"""


def button(layout, text, action, primary=False):
    item = QPushButton(text)
    if primary:
        item.setObjectName("primary")
    item.setStyleSheet(CSS)
    item.clicked.connect(action)
    layout.addWidget(item)
    return item


class ViewsGallery(Gallery):
    def _choose_demo(self, event):
        self.tabs.setCurrentIndex(0)

    def _show_demo(self, conditional):
        self.caption.setText("Prototipo visual   ·   PG-03")
        preview = QWidget()
        self.tabs.addTab(preview, "Vista previa")
        self.tabs.addTab(QLabel("Cada vista conserva columnas, anchos, orden, resúmenes y filtros de cabecera."), "Propiedades")
        self.tabs.addTab(QLabel("Cambia el filtro Norte por Sur y pulsa Guardar como.\n"
                                "Las vistas de esta maqueta duran hasta cerrar la ventana."), "Ejemplo")
        layout = QVBoxLayout(preview)
        layout.setContentsMargins(0, 20, 0, 0)
        layout.setSpacing(16)
        border = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        views = panel(layout, padding=16, style=border)
        title = QHBoxLayout()
        views.addLayout(title)
        label(title, "Mis vistas", "font-size:19px;font-weight:600;")
        title.addStretch()
        self.manage = button(title, "Administrar  ▾", self.menu)
        button(title, "Guardar como…", self.save_as, True)
        self.scroll = QScrollArea()
        self.scroll.setStyleSheet("QScrollArea {border:none;background:white;}")
        self.scroll.setFixedHeight(54)
        self.scroll.setWidgetResizable(True)
        views.addWidget(self.scroll)
        card = panel(layout, padding=16, style=border)
        layout.setStretch(1, 1)
        heading = QHBoxLayout()
        card.addLayout(heading)
        label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
        heading.addStretch()
        self.note = label(heading, "", "color:#a05800;font-size:13px;")
        self.undo = button(heading, "Restaurar", lambda: self.apply_view(self.active))
        self.save = button(heading, "Actualizar vista", self.overwrite)
        button(heading, "Columnas", lambda: self.grid.show_columns_panel())
        self.grid = PowerGrid([
            ColumnDef("name", "Asesor", width=206),
            ColumnDef("region", "Regional", width=154),
            ColumnDef("goal", "Meta", type="number", width=166, format="$ #,##0"),
            ColumnDef("sales", "Ventas", type="number", width=163, format="$ #,##0"),
            ColumnDef("fee", "Comisión", type="number", stretch=True, format="$ #,##0"),
        ], rows=ROWS, row_height=43, zebra=False, tokens={"font_size":"11pt"})
        card.addWidget(self.grid, 1)
        self.footer = label(card, "", "color:#52657e;font-size:14px;")
        self.default = "Regional Norte"
        self.views = {"General": (self.grid.save_state(), {}),
                      self.default: (self.grid.save_state(), {"region": ("eq", "Norte")}),
                      "Ventas altas": (self.grid.save_state(), {"sales": ("ge", "3000000")}),
                      "Solo comisiones": (self.grid.save_state(), {})}
        self.views[self.default][0]["sort"] = {"key":"sales", "order":"desc"}
        self.views["Ventas altas"][0]["sort"] = {"key":"sales", "order":"desc"}
        compact = self.views["Solo comisiones"][0]
        compact["sort"] = {"key":"fee", "order":"desc"}
        for col in compact["columns"]:
            col["visible"] = col["key"] not in ("sales", "goal")
        self.active = self.default
        self.loading = False
        self.grid.filtersChanged.connect(self.refresh)
        self.grid.stateChanged.connect(self.refresh)
        self.apply_view(self.default)

    def snapshot(self):
        state = self.grid.save_state()
        filters = {k:self.grid.filter_of(k) for k in self.grid.column_keys()
                   if self.grid.filter_of(k)[1]}
        return state, filters

    def rebuild(self):
        container = QWidget()
        container.setStyleSheet("background:white;")
        bar = QHBoxLayout(container)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(9)
        for name in self.views:
            item = button(bar, ("★  " if name == self.default else "") + name,
                          lambda checked, n=name: self.switch(n))
            item.setCheckable(True)
            item.setChecked(name == self.active)
            if name == self.active:
                self.current = item
        bar.addStretch()
        self.scroll.setWidget(container)
        QTimer.singleShot(0, lambda: self.scroll.ensureWidgetVisible(self.current))

    def switch(self, name):
        if self.dirty and name != self.active:
            if QMessageBox.question(self, "Cambiar de vista", "¿Descartar los cambios de la vista actual?") != QMessageBox.Yes:
                self.rebuild()
                return
        if name == self.active:
            self.current.setChecked(True)
        else:
            self.apply_view(name)

    def apply_view(self, name):
        self.loading = True
        self.active = name
        state, filters = self.views[name]
        self.grid.clear_filters()
        self.grid.restore_state(state)
        for key, (op, text) in filters.items():
            self.grid.set_filter(key, op, text)
        self.base = self.snapshot()
        self.loading = False
        self.rebuild()
        self.refresh()

    def refresh(self):
        if self.loading:
            return
        state, filters = self.snapshot()
        def comparable(s):
            return [(c["key"], c["visible"], c["width"] if c["key"] != "fee" else 0)
                    for c in s["columns"]], s["sort"], s["filters_visible"]
        self.dirty = comparable(state) != comparable(self.base[0]) or filters != self.base[1]
        self.note.setText("Sin guardar" if self.dirty else "")
        self.undo.setVisible(self.dirty)
        self.save.setVisible(self.dirty and self.active != "General")
        n = len(filters)
        parts = [f"{self.grid.visible_row_count()} de {len(ROWS)} registros",
                 "1 filtro activo" if n == 1 else f"{n} filtros activos"]
        if state["sort"]:
            sort = state["sort"]
            parts.append(self.grid.column_def(sort["key"]).title +
                         (" descendente" if sort["order"] == "desc" else " ascendente"))
        if self.default == self.active:
            parts.append("★  Predeterminada")
        self.footer.setText("     ·     ".join(parts))

    def overwrite(self):
        self.views[self.active] = self.base = self.snapshot()
        self.refresh()

    def save_as(self, checked=False, rename=False):
        name, ok = QInputDialog.getText(self, "Renombrar" if rename else "Guardar como",
                                        "Nombre de la vista", text=self.active if rename else "")
        name = name.strip()
        if not ok or (rename and name == self.active):
            return
        if not name or name.casefold() in [k.casefold() for k in self.views]:
            QMessageBox.warning(self, "Mis vistas", "Escribe un nombre único.")
            return
        if rename:
            self.views[name] = self.views.pop(self.active)
            if self.default == self.active:
                self.default = name
        else:
            self.views[name] = self.base = self.snapshot()
        self.active = name
        self.rebuild()
        self.refresh()

    def menu(self):
        menu = QMenu(self)
        default = menu.addAction("Usar como predeterminada")
        default.setEnabled(self.active != self.default)
        rename = menu.addAction("Renombrar…")
        delete = menu.addAction("Eliminar…")
        rename.setEnabled(self.active != "General")
        delete.setEnabled(self.active != "General")
        action = menu.exec(self.manage.mapToGlobal(self.manage.rect().bottomLeft()))
        if action == default:
            self.default = self.active
            self.rebuild()
            self.refresh()
        elif action == rename:
            self.save_as(rename=True)
        elif action == delete and QMessageBox.question(self, "Eliminar vista", f"¿Eliminar «{self.active}»?") == QMessageBox.Yes:
            del self.views[self.active]
            if self.default == self.active:
                self.default = "General"
            self.apply_view(self.default)
        menu.deleteLater()


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = ViewsGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen, CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
