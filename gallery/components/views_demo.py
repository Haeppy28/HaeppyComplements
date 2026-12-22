"""PG-03 host example. Names, ids and dialogs are owned by the gallery."""
from uuid import uuid4
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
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


def build_views(ui, tabs, preview, panel, label):
    ui.views_demo = ViewsDemo(tabs, preview, panel, label)
    ui.grid = ui.views_demo.grid


class ViewsDemo:
    def __init__(self, tabs, preview, panel, label):
        self.host = preview
        tabs.addTab(QLabel("Cada vista conserva columnas, anchos, orden, resúmenes y filtros de cabecera."), "Propiedades")
        tabs.addTab(QLabel("Cambia el filtro Norte por Sur y pulsa Guardar como.\n"
                                "Las vistas de esta demostración duran hasta cambiar de módulo o cerrar la ventana."), "Ejemplo")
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
        self.undo = button(heading, "Restaurar", lambda: self.grid.revert_view())
        self.save = button(heading, "Actualizar vista", self.overwrite)
        button(heading, "Columnas", lambda: self.grid.show_columns_panel())
        self.grid = PowerGrid([
            ColumnDef("name", "Asesor", width=206),
            ColumnDef("region", "Regional", width=154),
            ColumnDef("goal", "Meta", type="number", width=166, format="$ #,##0"),
            ColumnDef("sales", "Ventas", type="number", width=163, format="$ #,##0"),
            ColumnDef("fee", "Comisión", type="number", stretch=True, format="$ #,##0"),
        ], rows=[r[:] for r in ROWS], row_height=43, zebra=False, tokens={"font_size":"11pt"})
        card.addWidget(self.grid, 1)
        self.footer = label(card, "", "color:#52657e;font-size:14px;")
        grid = self.grid
        general = grid.create_view("General")
        grid.set_filter("region", "eq", "Norte")
        grid.sort_by("sales", "desc")
        north = grid.create_view("Regional Norte", default=True)
        grid.clear_filters()
        grid.set_filter("sales", "ge", "3000000")
        high = grid.create_view("Ventas altas")
        grid.reset_view()
        for key in ("sales", "goal"):
            grid.set_column_visible(key, False)
        grid.sort_by("fee", "desc")
        compact = grid.create_view("Solo comisiones")
        views = [general, north, high, compact]
        for key, view in enumerate(views):
            view["id"] = key
        grid.set_views(views)
        grid.apply_default_view()
        grid.filtersChanged.connect(self.refresh)
        grid.stateChanged.connect(self.refresh)
        grid.viewDirtyChanged.connect(self.refresh)
        grid.viewApplied.connect(self.rebuild)
        grid.viewsChanged.connect(self.rebuild)
        self.rebuild()

    def rebuild(self):
        container = QWidget()
        container.setStyleSheet("background:white;")
        bar = QHBoxLayout(container)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(9)
        current = None
        for view in self.grid.get_views():
            key = view["id"]
            item = button(bar, ("★  " if view["default"] else "") + view["name"],
                          lambda checked, k=key: self.switch(k))
            item.setCheckable(True)
            item.setChecked(key == self.grid.current_view_id())
            if item.isChecked():
                current = item
        bar.addStretch()
        self.scroll.setWidget(container)
        if current:
            self.scroll.ensureWidgetVisible(current)
        self.refresh()

    def switch(self, key):
        if key == self.grid.current_view_id():
            self.rebuild()
            return
        if self.grid.has_view_changes() and QMessageBox.question(
                self.host, "Cambiar de vista", "¿Descartar los cambios de la vista actual?") != QMessageBox.Yes:
            self.rebuild()
            return
        self.grid.apply_view(key)

    def refresh(self):
        state = self.grid.save_state(include_filters=True)
        dirty = self.grid.has_view_changes()
        self.note.setText("Sin guardar" if dirty else "")
        self.undo.setVisible(dirty)
        self.save.setVisible(dirty and self.grid.current_view_id() not in (None, 0))
        n = len(state["filters"])
        parts = [f"{self.grid.visible_row_count()} de {len(ROWS)} registros",
                 "1 filtro activo" if n == 1 else f"{n} filtros activos"]
        if state["sort"]:
            sort = state["sort"]
            parts.append(self.grid.column_def(sort["key"]).title +
                         (" descendente" if sort["order"] == "desc" else " ascendente"))
        if (self.grid.current_view() or {}).get("default"):
            parts.append("★  Predeterminada")
        self.footer.setText("     ·     ".join(parts))

    def overwrite(self):
        self.grid.update_view(self.grid.current_view_id())

    def save_as(self, checked=False, rename=False):
        active = self.grid.current_view()
        name, ok = QInputDialog.getText(self.host, "Renombrar" if rename else "Guardar como",
                                        "Nombre de la vista", text=active["name"] if rename else "")
        if not ok:
            return
        try:
            if rename:
                self.grid.rename_view(active["id"], name)
            else:
                view = self.grid.create_view(name)
                view["id"] = str(uuid4())
                self.grid.set_views([*self.grid.get_views(), view])
                self.grid.apply_view(view["id"])
        except ValueError:
            QMessageBox.warning(self.host, "Mis vistas", "Escribe un nombre único.")

    def menu(self):
        active = self.grid.current_view()
        key = active["id"]
        menu = QMenu(self.host)
        default = menu.addAction("Usar como predeterminada")
        default.setEnabled(not active["default"])
        rename = menu.addAction("Renombrar…")
        delete = menu.addAction("Eliminar…")
        rename.setEnabled(key != 0)
        delete.setEnabled(key != 0)
        action = menu.exec(self.manage.mapToGlobal(self.manage.rect().bottomLeft()))
        if action == default:
            self.grid.set_default_view(key)
        elif action == rename:
            self.save_as(rename=True)
        elif action == delete and QMessageBox.question(
                self.host, "Eliminar vista", f"¿Eliminar «{active['name']}»?") == QMessageBox.Yes:
            if active["default"]:
                self.grid.set_default_view(0)
            self.grid.remove_view(key)
            self.grid.apply_default_view()
        menu.deleteLater()
