"""demo_nomina_db.py - PowerGrid + SQLite real (nomina).

Requiere haber generado la base primero:
    python ejemplos/example_db_sql/build_db.py

Estructura (lazy loading con SQL real):
  Nivel 1: documentos de nomina (428)          -> empleados por doc_key
  Nivel 2: empleados del documento (hasta 241) -> conceptos por doc_key + CEDULA
  Nivel 3: conceptos liquidados del empleado

El contador de consultas SQL muestra cuantas consultas reales se han
realizado: solo las de los documentos/empleados que el usuario expande.
"""

import os
import sqlite3
import sys

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QMessageBox,
)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "example_db_sql", "nomina.db")

# ============================================================================
# Iconos del menú del encabezado (carpeta example_icons)
# ============================================================================
# PowerGrid trae iconos por defecto; aquí se cargan SVGs de ejemplo desde la
# carpeta example_icons. Estados: normal | checked | selected (hover sin
# marcar) | selected_checked (hover + marcada) | disabled.
# Cada valor: "archivo.svg" (colores propios) o ("archivo.svg", "#color").
EXAMPLE_ICONS = os.path.join(BASE, "example_icons")


def _menu_icon(name):
    return os.path.join(EXAMPLE_ICONS, name)


MENU_ICON_CONFIG = {
    "asc": {
        "normal":           _menu_icon("sort_up.svg"),
        "selected":         (_menu_icon("sort_up.svg"), "#ffffff"),
        "selected_checked": ("check.svg", "#ffffff"),
    },
    "desc": {
        "normal":           _menu_icon("sort_down.svg"),
        "selected":         (_menu_icon("sort_down.svg"), "#ffffff"),
        "selected_checked": ("check.svg", "#ffffff"),
    },
    "clear": {
        "normal":   _menu_icon("sort_clear.svg"),
        "selected": (_menu_icon("sort_clear.svg"), "#ffffff"),
    },
    "copy": {
        "normal":   _menu_icon("clipboard.svg"),
        "selected": (_menu_icon("clipboard.svg"), "#ffffff"),
    },
    "filters": {
        "normal":           _menu_icon("filter_funnel.svg"),
        "selected":         (_menu_icon("filter_funnel.svg"), "#ffffff"),
        "checked":          _menu_icon("not_filter_funnel.svg"),
        "selected_checked": ("not_filter_funnel.svg", "#ffffff"),
    },
    "export": {
        "normal":   _menu_icon("excel.svg"),
        "selected": (_menu_icon("excel.svg"), "#ffffff"),
    },
}

# ============================================================================
# Columnas
# ============================================================================
HEADERS = [
    ColumnDef("doc_key",   type="text",   width=105, is_key=True, summary="count"),
    ColumnDef("FECHA",     type="date",   width=95,  format="dd/MM/yyyy", filter_operator=">="),
    ColumnDef("NMTIPO",    type="text",   width=70),
    ColumnDef("NMNUMERO",  type="number", width=85),
    ColumnDef("DEVENGOS",  type="number", width=110, format="#,##0.00", summary="sum"),
    ColumnDef("DEDUCCIONES", type="number", width=110, format="#,##0.00", summary="sum"),
    ColumnDef("NETO A PAGAR", type="number", width=115, format="#,##0.00", summary="sum"),
]

EMP_HEADERS = [
    ColumnDef("CEDULA",    type="text",   width=100, is_key=True, summary="count"),
    ColumnDef("NOMBRE",    type="text",   width=300),
    ColumnDef("DEVENGO",   type="number", width=110, format="#,##0.00", summary="sum"),
    ColumnDef("DEDUCCION", type="number", width=110, format="#,##0.00", summary="sum"),
    ColumnDef("NETO",      type="number", width=110, format="#,##0.00", summary="sum"),
    ColumnDef("CONCEPTOS", type="number", width=95, summary="sum"),
]

CONCEPT_HEADERS = [
    ColumnDef("CPTO",       type="text",   width=60),
    ColumnDef("NOMBRECPTO", type="text",   width=240),
    ColumnDef("FECHA",      type="date",   width=90, format="dd/MM/yyyy"),
    ColumnDef("DEVENGO",    type="number", width=100, format="#,##0.00", summary="sum"),
    ColumnDef("DEDUCCION",  type="number", width=100, format="#,##0.00", summary="sum"),
    ColumnDef("VALOR",      type="number", width=100, format="#,##0.00", summary="sum"),
    ColumnDef("TPCPTO",     type="text",   width=60),
    ColumnDef("GRUPO",      type="text",   width=65),
    ColumnDef("NOMBRECARG", type="text",   width=220),
    ColumnDef("NOMBRECCO",  type="text",   width=180),
    ColumnDef("NOMBREZONA", type="text",   width=120),
]

# ============================================================================
# Consultas SQL
# ============================================================================
Q_DOCS = (
    "SELECT doc_key, FECHA, NMTIPO, NMNUMERO, DEVENGOS, DEDUCCIONES, "
    "neto_a_pagar FROM documentos ORDER BY fecha_iso, NMTIPO, NMNUMERO"
)

Q_EMPLOYEES = """
    SELECT CEDULA, NOMBRE,
           SUM(DEVENGO)              AS DEVENGO,
           SUM(DEDUCCION)            AS DEDUCCION,
           SUM(DEVENGO)-SUM(DEDUCCION) AS NETO,
           COUNT(*)                  AS CONCEPTOS
    FROM transacciones
    WHERE doc_key = ?
    GROUP BY CEDULA, NOMBRE
    ORDER BY NOMBRE
"""

Q_CONCEPTS = """
    SELECT CPTO, NOMBRECPTO, FECHA, DEVENGO, DEDUCCION, VALOR, TPCPTO, GRUPO,
           NOMBRECARG, NOMBRECCO, NOMBREZONA
    FROM transacciones
    WHERE doc_key = ? AND CEDULA = ?
    ORDER BY CPTO
"""

Q_MAX_DOC = (
    "SELECT doc_key, COUNT(DISTINCT cedula) AS n "
    "FROM transacciones GROUP BY doc_key ORDER BY n DESC LIMIT 1"
)

class NominaDbWindow(QMainWindow):
    """Ventana de demostracion con lazy loading real sobre SQLite."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("PowerGrid - Nomina SQLite (lazy loading real)")
        self.resize(1250, 750)

        if not os.path.exists(DB_PATH):
            QMessageBox.critical(
                self, "Base no encontrada",
                "No existe nomina.db.\nEjecuta primero:\n"
                "python ejemplos/example_db_sql/build_db.py",
            )
            sys.exit(1)

        self._conn = sqlite3.connect(DB_PATH)
        self._conn.row_factory = sqlite3.Row
        self._queries = 0
        self._current_doc = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Toolbar ---
        toolbar = QHBoxLayout()
        btn_max = QPushButton("Expandir doc con mas empleados")
        btn_max.clicked.connect(self._expand_max_doc)
        toolbar.addWidget(btn_max)
        btn_first = QPushButton("Expandir primer doc")
        btn_first.clicked.connect(lambda: self.grid._toggle_subtable(0))
        toolbar.addWidget(btn_first)
        btn_clear = QPushButton("Limpiar filtros")
        btn_clear.clicked.connect(lambda: self.grid.clear_filters())
        toolbar.addWidget(btn_clear)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # --- Tabla principal: documentos (carga inicial: SOLO 428 filas) ---
        docs = self._fetch_docs()
        self.grid = setup_table(
            columns=HEADERS,
            data=docs,
            filters=True,
            filter_visible=True,
            summaries=["sum", "count"],
            editable=False,
            row_height=22,
            filter_row_height=22,
            stretch_last_section= False,
        )

        # Nivel 1 -> Empleados (lazy sincrono: SQL por doc_key)
        self.grid.set_subtable_config(
            columns=EMP_HEADERS,
            summaries=["sum", "count"],
            title="Detalle de empleados - documento {doc_key}",
        )
        self.grid.set_expandable(True)
        self.grid.set_subtable_loader(self._load_employees)

        # Nivel 2 -> Conceptos (lazy sincrono: SQL por doc_key + CEDULA)
        emp_grid = self.grid.sub_grid()
        emp_grid.set_subtable_config(
            columns=CONCEPT_HEADERS,
            summaries=["sum", "count"],
            title="Conceptos liquidados para el empleado {CEDULA} - {NOMBRE}",
        )
        emp_grid.set_expandable(True)
        emp_grid.set_subtable_loader(self._load_concepts)

        # Mismos iconos de ejemplo para las subtablas de nivel 1.
        #emp_grid.set_menu_icons(MENU_ICON_CONFIG)

        layout.addWidget(self.grid)

        # --- Status ---
        self.status = QLabel("")
        layout.addWidget(self.status)
        self._update_status("Listo")

        self.showMaximized()
    # ============================ Consultas SQL ============================
    def _fetch_docs(self):
        """Consulta inicial: SOLO los documentos, sin tocar transacciones."""
        self._queries += 1
        cur = self._conn.execute(Q_DOCS)
        return [list(r) for r in cur.fetchall()]

    def _load_employees(self, doc_key):
        """Loader nivel 1: empleados del documento (SQL agrupado por CEDULA)."""
        self._current_doc = doc_key
        self._queries += 1
        cur = self._conn.execute(Q_EMPLOYEES, (doc_key,))
        rows = [list(r) for r in cur.fetchall()]
        self._update_status(
            f"Consulta {self._queries}: {len(rows)} empleados del documento {doc_key}"
        )
        return rows

    def _load_concepts(self, cedula):
        """Loader nivel 2: conceptos del empleado dentro del documento actual."""
        self._queries += 1
        cur = self._conn.execute(Q_CONCEPTS, (self._current_doc, cedula))
        rows = [list(r) for r in cur.fetchall()]
        self._update_status(
            f"Consulta {self._queries}: {len(rows)} conceptos del empleado {cedula} "
            f"(doc {self._current_doc})"
        )
        return rows

    # ============================ Acciones ============================
    def _expand_max_doc(self):
        self._queries += 1
        row = self._conn.execute(Q_MAX_DOC).fetchone()
        doc_key = row["doc_key"]
        src = self._find_source_row(doc_key)
        if src is not None:
            self.grid._toggle_subtable(src)
            self._update_status(f"{doc_key}: {row['n']} empleados (consulta {self._queries})")

    def _find_source_row(self, doc_key):
        for r in range(self.grid._model.rowCount()):
            if str(self.grid._model.get_raw_value(r, 0)) == str(doc_key):
                return r
        return None

    def _update_status(self, msg):
        self.status.setText(f"Consultas SQL: {self._queries} | {msg}")

    def closeEvent(self, event):
        try:
            self._conn.close()
        except Exception:
            pass
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = NominaDbWindow()
    w.show()
    sys.exit(app.exec())
