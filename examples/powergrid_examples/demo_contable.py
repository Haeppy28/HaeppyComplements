"""
Demo - Tabla contable usando PowerGrid.

Muestra todas las funcionalidades: filtros, resumenes, edicion,
sub-tablas exportables.

Ejecutar: python ejemplos/demo_contable.py
"""

import os
import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QHBoxLayout, QLabel, QMessageBox, QGroupBox
)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from haeppycomplements.powergrid import PowerGrid, ColumnDef


HEADERS = [
    ColumnDef("codigo", "Codigo", width=100, editable=True, is_key=True),
    ColumnDef("fecha", "Fecha", type="date", width=120, editable=True),
    ColumnDef("doc", "Doc.", width=110, editable=True),
    ColumnDef("tercero", "Tercero", width=140, editable=True),
    ColumnDef("debito", "Debito", type="number", width=110, editable=True,
              summary="sum", format="$#,##0.00",
              foreground=lambda r: "#16a34a" if r[4] and float(r[4]) > 1000 else None),
    ColumnDef("credito", "Credito", type="number", width=110, editable=True,
              summary="sum", format="$#,##0.00",
              foreground=lambda r: "#dc2626" if r[5] and float(r[5]) > 1000 else None),
    ColumnDef("estado", "Estado", type="combo", width=120, editable=True,
              items=["Aprobado", "Anulado", "En Proceso", "Pendiente"]),
    ColumnDef("sel", "Sel", type="checkbox", width=60),
]

DATA = [
    ["DOC-001", "15/01/2024", "Factura 001",  "Cliente A",    1500.00, 0.00,    "Aprobado",  True],
    ["DOC-002", "16/01/2024", "Factura 002",  "Proveedor B",  0.00,    2300.50, "En Proceso", False],
    ["DOC-003", "17/01/2024", "Nota Debito",  "Cliente C",    500.75,  0.00,    "Anulado",   True],
    ["DOC-004", "18/01/2024", "Factura 003",  "Cliente A",    3200.00, 0.00,    "Aprobado",  False],
    ["DOC-005", "19/01/2024", "Recibo",       "Proveedor D",  0.00,    1200.00, "En Proceso", False],
    ["DOC-006", "20/01/2024", "Factura 004",  "Cliente E",    4500.00, 0.00,    "Aprobado",  True],
]

SUBTABLE_DATA = {
    0: [["Cuenta 1105", "1500.00", "0.00"],   ["Cuenta 1305", "0.00", "1500.00"]],
    1: [["Cuenta 2205", "0.00", "2300.50"],   ["Cuenta 1105", "2300.50", "0.00"]],
    3: [["Cuenta 1105", "3200.00", "0.00"],   ["Cuenta 1305", "0.00", "3200.00"]],
    4: [["Cuenta 1105", "0.00", "1200.00"],   ["Cuenta 2205", "1200.00", "0.00"]],
}
SUBTABLE_HEADERS = ["Cuenta", "Debito", "Credito"]


class DemoWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PowerGrid - Demo Contable")
        self.setGeometry(100, 100, 1400, 800)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Toolbar
        toolbar = QHBoxLayout()

        btn_add = QPushButton("Agregar Fila")
        btn_add.clicked.connect(self._add_row)
        toolbar.addWidget(btn_add)

        btn_del = QPushButton("Eliminar Fila")
        btn_del.clicked.connect(self._del_row)
        toolbar.addWidget(btn_del)

        btn_data = QPushButton("Ver Datos")
        btn_data.clicked.connect(self._show_data)
        toolbar.addWidget(btn_data)

        btn_filt = QPushButton("Toggle Filtros")
        btn_filt.clicked.connect(self._toggle_filters)
        toolbar.addWidget(btn_filt)

        btn_clear = QPushButton("Limpiar Filtros")
        btn_clear.clicked.connect(self._clear_filters)
        toolbar.addWidget(btn_clear)

        toolbar.addStretch()

        # Panel dinamico
        dyn = QGroupBox("Opciones")
        dyn_l = QHBoxLayout()

        btn_exp = QPushButton("Toggle Expandibles")
        btn_exp.clicked.connect(self._toggle_expand)
        dyn_l.addWidget(btn_exp)

        btn_reset = QPushButton("Reset Datos")
        btn_reset.clicked.connect(self._reset)
        dyn_l.addWidget(btn_reset)

        dyn_l.addStretch()
        dyn.setLayout(dyn_l)

        # Tabla con nueva configuracion
        self.grid = PowerGrid(HEADERS, DATA, parent=central, summary=True,
                              editable=True)

        # Sub-tablas
        self.grid.set_expandable(False)
        self.grid.set_subtable_data(SUBTABLE_DATA, SUBTABLE_HEADERS)

        # Status
        self.status = QLabel("Listo | 6 filas | 8 columnas")

        # Ensamblar
        layout.addLayout(toolbar)
        layout.addWidget(dyn)
        layout.addWidget(self.grid)
        layout.addWidget(self.status)

    def _add_row(self):
        self.grid.add_row(["DOC-%03d" % (self.grid.row_count() + 1), "01/02/2024", "", "",
                           0.0, 0.0, "Pendiente", False])
        self._update_status()

    def _del_row(self):
        self.grid.delete_selected_row()
        self._update_status()

    def _show_data(self):
        data = self.grid.visible_rows()
        text = f"Total filas: {len(data)}\n\n"
        for i, row in enumerate(data[:8]):
            text += f"Fila {i+1}: {row[:5]}...\n"
        if len(data) > 8:
            text += f"... y {len(data)-8} mas"
        QMessageBox.information(self, "Datos", text)

    def _toggle_filters(self):
        nuevo = not self.grid.filters_visible()
        self.grid.set_filters_visible(nuevo)
        QMessageBox.information(
            self, "Filtros",
            f"Filtros de cajas {'visibles' if nuevo else 'ocultos'}."
        )

    def _clear_filters(self):
        self.grid.clear_filters()

    def _toggle_expand(self):
        nuevo = not self.grid.is_expandable()
        self.grid.set_expandable(nuevo)
        QMessageBox.information(
            self, "Expandibles",
            f"Sub-tablas {'activadas' if nuevo else 'desactivadas'}.\n"
            "Doble clic en fila para ver detalle."
        )

    def _reset(self):
        self.grid.set_rows(DATA)
        self.grid.clear_filters()
        self._update_status()

    def _update_status(self):
        v = self.grid.visible_row_count()
        t = self.grid.row_count()
        self.status.setText(f"Filas: {v}/{t} | Columnas: {len(HEADERS)}")

    def showEvent(self, event):
        super().showEvent(event)
        self._update_status()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = DemoWindow()
    w.show()
    sys.exit(app.exec())