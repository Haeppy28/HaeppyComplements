"""
Demo - PowerGrid con temas: claro, oscuro y tokens personalizados.

Muestra set_style("light" | "dark") y set_tokens({...}) para cambiar los colores
en caliente, ademas de guardar y restaurar la vista (columnas, orden, resumen).

Ejecutar: python demo_style_contable.py
"""

import os
import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QHBoxLayout, QLabel, QGroupBox
)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
from haeppycomplements.powergrid import PowerGrid, ColumnDef

STATES = ["Aprobado", "Anulado", "En Proceso", "Pendiente"]
BADGES = {"Aprobado": "success", "Anulado": "danger", "En Proceso": "info",
          "Pendiente": "warning"}

HEADERS = [
    ColumnDef("codigo", "Codigo", width=100, editable=True, is_key=True, summary="count"),
    ColumnDef("fecha", "Fecha", type="date", width=120, editable=True, filter_operator=">="),
    ColumnDef("doc", "Doc.", width=110, editable=True),
    ColumnDef("tercero", "Tercero", width=140, editable=True),
    ColumnDef("debito", "Debito", type="number", width=110, editable=True, summary="sum",
              format="$#,##0.00", filter_operator=">="),
    ColumnDef("credito", "Credito", type="number", width=110, editable=True, summary="sum",
              format="$#,##0.00", filter_operator=">="),
    ColumnDef("estado", "Estado", type="combo", width=120, editable=True, items=STATES,
              badges=BADGES),
    ColumnDef("sel", "Sel", type="checkbox", width=60),
    ColumnDef("cuenta", "Cuenta", width=120, editable=True),
    ColumnDef("moneda", "Moneda", type="combo", width=100, editable=True,
              items=["COP", "USD", "EUR"]),
    ColumnDef("tasa", "TasaCambio", type="number", width=100, editable=True,
              format="#,##0.00", summary="avg", filter_operator=">="),
    ColumnDef("obs", "Observacion", width=300, editable=True),
]


def _build_data():
    rows = []
    for i in range(1, 33):
        debit = 0.0 if i % 2 == 0 else 500.0 + i * 97.5
        credit = 700.0 + i * 41.25 if i % 2 == 0 else 0.0
        month, day = (1, 14 + i) if i <= 17 else (2, i - 17)
        rows.append([
            f"DOC-{i:03d}", f"{day:02d}/{month:02d}/2024", f"Factura {i:03d}",
            f"{'Cliente' if i % 2 else 'Proveedor'} {chr(64 + (i - 1) % 26 + 1)}",
            debit, credit, STATES[i % 4], i % 5 == 0,
            "4130" if i % 2 else "2205", ["COP", "USD", "EUR"][i % 3],
            [1.0, 3900.0, 4500.0][i % 3], f"Observacion {i}",
        ])
    return rows


DATA = _build_data()

SUBTABLE_HEADERS = [
    ColumnDef("cuenta", "Cuenta", width=120),
    ColumnDef("debito", "Debito", type="number", width=110, format="#,##0.00"),
    ColumnDef("credito", "Credito", type="number", width=110, format="#,##0.00"),
]

SUBTABLE_DATA = {
    0: [["Cuenta 2205", 0.0, 2300.50], ["Cuenta 1105", 2300.50, 0.0]],
    1: [["Cuenta 1105", 3200.0, 0.0], ["Cuenta 1305", 0.0, 3200.0]],
    2: [["Cuenta 1105", 0.0, 1200.0], ["Cuenta 2205", 1200.0, 0.0]],
}

TOKENS_GREEN = {"accent": "#16a34a", "accent_soft": "#dcfce7", "header_bg": "#ecfdf5"}
TOKENS_VIOLET = {"accent": "#7c3aed", "accent_soft": "#ede9fe", "header_bg": "#f5f3ff"}


class DemoStyleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PowerGrid - Demo de temas")
        self.setGeometry(100, 100, 1400, 800)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.grid = PowerGrid(HEADERS, DATA, parent=central, summary=True, editable=True)
        self.grid.set_subtable_data(SUBTABLE_DATA, SUBTABLE_HEADERS)
        self._saved_state = None

        toolbar = QHBoxLayout()
        for text, slot in [
            ("Mostrar/Ocultar filtros", self._toggle_filters),
            ("Agregar fila", self._add_row),
            ("Eliminar fila", self._del_row),
            ("Guardar vista", self._save_view),
            ("Restaurar vista", self._restore_view),
        ]:
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            toolbar.addWidget(btn)
        toolbar.addStretch()

        themes = QGroupBox("Tema")
        themes_l = QHBoxLayout()
        for text, slot in [
            ("Claro", lambda: self._set_style("light")),
            ("Oscuro", lambda: self._set_style("dark")),
            ("Acento verde", lambda: self._set_tokens(TOKENS_GREEN, "verde")),
            ("Acento violeta", lambda: self._set_tokens(TOKENS_VIOLET, "violeta")),
            ("Subtablas on/off", self._toggle_expand),
        ]:
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            themes_l.addWidget(btn)
        themes_l.addStretch()
        themes.setLayout(themes_l)

        self.status = QLabel("")
        layout.addLayout(toolbar)
        layout.addWidget(themes)
        layout.addWidget(self.grid)
        layout.addWidget(self.status)
        self._update_status()

    def _set_style(self, name):
        self.grid.set_tokens({})
        self.grid.set_style(name)
        self.status.setText(f"Tema: {name}")

    def _set_tokens(self, tokens, label):
        self.grid.set_tokens(tokens)
        self.status.setText(f"Tokens personalizados: {label}")

    def _add_row(self):
        n = self.grid.row_count() + 1
        self.grid.add_row([f"DOC-{n:03d}", "01/03/2024", "", "", 0.0, 0.0, "Pendiente",
                           False, "", "COP", 1.0, ""])
        self._update_status()

    def _del_row(self):
        self.grid.delete_selected_row()
        self._update_status()

    def _save_view(self):
        self._saved_state = self.grid.save_state()
        self.status.setText("Vista guardada")

    def _restore_view(self):
        if self._saved_state is not None:
            self.grid.restore_state(self._saved_state)
            self.status.setText("Vista restaurada")

    def _toggle_filters(self):
        self.grid.set_filters_visible(not self.grid.filters_visible())

    def _toggle_expand(self):
        self.grid.set_expandable(not self.grid.is_expandable())

    def _update_status(self):
        self.status.setText(
            f"Filas: {self.grid.visible_row_count()}/{self.grid.row_count()} | "
            f"Columnas: {len(HEADERS)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = DemoStyleWindow()
    w.show()
    sys.exit(app.exec())
