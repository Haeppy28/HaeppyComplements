"""
demo_lazy_subtables.py - Lazy loading de SubTablas en PowerGrid.

Escenario: 20 documentos de nomina, cada uno con 100 empleados y cada empleado
con 4 conceptos liquidados. Con el modelo ANTIGUO (set_subtable_data) habria
que consultar 20 + 2000 + 8000 = ~10.020 registros al iniciar, aunque el usuario
solo vea los 20 documentos.

Con lazy loading SOLO se consulta lo que el usuario expande:
  - Documentos            : 20 registros (inicial)
  - Empleados de un doc   : 100  (solo al expandir ese documento)
  - Conceptos de un emp   : 4    (solo al expandir ese empleado)

Niveles de carga:
  Nivel 1 (Documentos -> Empleados): ASINCRONO via la senal subtableKeyRequested
      (QTimer simula la latencia de la DB; la respuesta se envia con
      load_subtable_data(rows, key=key)).
  Nivel 2 (Empleados -> Conceptos) : SINCRONO via set_subtable_loader().
"""

import os
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton,  QAbstractItemView
)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef


# ============================================================================
# "Base de datos" simulada
# ============================================================================
def _build_db():
    doc_emp = {}
    emp_concept = {}
    for d in range(1, 21):
        doc = f"DOC-{d:03d}"
        emps = []
        for e in range(1, 101):
            emp = f"E-{d:04d}-{e:03d}"
            neto = round(1500000.0 + e * 12345.67, 2)
            emps.append([emp, f"Empleado {d}-{e}", neto])
            emp_concept[emp] = [
                ["Salario base", round(neto * 0.80, 2), "Devengo"],
                ["Subsidio transporte", 140606.00, "Devengo"],
                ["Salud", round(neto * 0.04, 2), "Descuento"],
                ["Pension", round(neto * 0.04, 2), "Descuento"],
            ]
        doc_emp[doc] = emps
    return doc_emp, emp_concept


DOC_EMPLOYEES, EMPLOYEE_CONCEPTS = _build_db()


# ============================================================================
# Columnas
# ============================================================================
HEADERS = [
    ColumnDef("Codigo",  type="text",   width=90,  is_key=True, summary= "count"),  # clave del padre
    ColumnDef("Fecha",   type="date",   width=90,  format="dd/MM/yyyy"),
    ColumnDef("Cliente", type="text",   width=160),
    ColumnDef("Total",   type="number", width=110, format="#,##0.00", summary="sum"),
]

SUB_EMPLOYEES_HEADERS = [
    ColumnDef("Codigo Empleado", type="text",   width=110, is_key=True),  # clave nivel 2
    ColumnDef("Nombre",          type="text",   width=200),
    ColumnDef("Neto a pagar",    type="number", width=130, format="#,##0.00", summary="sum"),
]

SUB_CONCEPTS_HEADERS = [
    ColumnDef("Concepto", type="text",   width=180),
    ColumnDef("Valor",    type="number", width=130, format="#,##0.00", summary="sum"),
    ColumnDef("Tipo",     type="text",   width=100),
]

class LazyDemoWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PowerGrid - Lazy Loading de SubTablas")
        self.resize(1000, 700)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        toolbar = QHBoxLayout()
        btn_doc1 = QPushButton("Expandir/Ocultar DOC-001 (asincrono)")
        btn_doc1.clicked.connect(lambda: self.grid._toggle_subtable(0))
        toolbar.addWidget(btn_doc1)
        btn_doc5 = QPushButton("Expandir/Ocultar DOC-005 (asincrono)")
        btn_doc5.clicked.connect(lambda: self.grid._toggle_subtable(4))
        toolbar.addWidget(btn_doc5)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        data = [
            [f"DOC-{d:03d}", "01/03/2025", f"Empresa {d}", round(20000000.0 + d * 123456.78, 2)]
            for d in range(1, 21)
        ]

        self.queries = 0
        self.status = QLabel("Consultas a la DB: 20 documentos | SubTablas: sin consultar")

        self.grid = setup_table(
            columns=HEADERS,
            data=data,
            filters=True,
            filter_visible=True,
            summaries=["sum", "count"],
            stretch_last_section=False,
            header_height=12,
            row_height= 28,
            filter_row_height=28
        )

        # --- Nivel 1: Documentos -> Empleados (LAZY asincrono por senal) ---
        self.grid.set_subtable_data(
            None, None,
            title="Detalle de empleados documento - {KEY}")  # solo encabezados
        self.grid.set_subtable_config(columns=SUB_EMPLOYEES_HEADERS,summaries=["sum", "count"], summaries_position="bottom")
        self.grid.set_expandable(True)
        self.grid.subtableKeyRequested.connect(self._on_employees_requested)

        # --- Nivel 2: Empleados -> Conceptos (LAZY sincrono por loader) ---
        emp_grid = self.grid.sub_grid()
        emp_grid.set_subtable_data(
            None, SUB_CONCEPTS_HEADERS,
            title="Conceptos liquidados para el empleado {KEY} - {Nombre}")
        emp_grid.set_expandable(True)
        emp_grid.set_subtable_loader(self._load_concepts)

        layout.addWidget(self.grid)
        layout.addWidget(self.status)
        self._update_status()

        self.showMaximized()

    # --- Nivel 1 (asincrono) ---
    def _on_employees_requested(self, key):
        """La senal llega al expandir un documento: se consulta SOLO esa clave."""
        self.queries += 1
        self._update_status(f"Consultando empleados de {key} ...")
        QTimer.singleShot(350, lambda: self._deliver_employees(key))  # latencia DB

    def _deliver_employees(self, key):
        rows = DOC_EMPLOYEES.get(key, [])
        self.grid.load_subtable_data(rows, key=key)  # respuesta a PowerGrid
        self._update_status(f"{key}: {len(rows)} empleados cargados")

    # --- Nivel 2 (sincrono) ---
    def _load_concepts(self, key):
        """Loader sincrono: devuelve las filas directamente."""
        self.queries += 1
        rows = EMPLOYEE_CONCEPTS.get(key, [])
        self._update_status(f"{key}: {len(rows)} conceptos cargados")
        return rows

    def _update_status(self, msg=None):
        base = f"Consultas a la DB: {self.queries + 20} (20 documentos + {self.queries} de SubTablas)"
        self.status.setText(f"{base} | {msg}" if msg else base)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = LazyDemoWindow()
    w.show()
    sys.exit(app.exec())