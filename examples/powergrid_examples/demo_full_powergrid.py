"""
Demo completa sobre el funcionamiento de PowerGrid
Muestra todas las funcionalidades de PowerGrid, incluyendo:
- Personalización de estilos mediante QSS
- Lazy loading de datos
- Subvistas (subviews) para mostrar información adicional
- Columnas con diferentes tipos de datos (texto, numérico, booleano, fecha, etc.)
Este demo está diseñado para mostrar cómo se puede utilizar PowerGrid en una aplicación real, y cómo se pueden combinar diferentes características para crear una experiencia de usuario rica y eficiente.
"""

import os
import sqlite3
import sys

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QMessageBox, QMenu, QToolBar
)

from PySide6.QtGui import QAction, QActionGroup, QKeySequence

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "example_db_sql", "nomina.db")
import haeppycomplements.powergrid as _hpg
STYLES_DIR = os.path.join(os.path.dirname(_hpg.__file__), "styles")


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
    ColumnDef("Sel",         type="checkbox", width=60),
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
# Iconos del menu del encabezado (parametrizables, sin tocar la libreria)
# ============================================================================
MENU_ICON_CONFIG = {
    "asc":     {"normal": "sort_up.svg",   "checked": "check.svg"},
    "desc":    {"normal": "sort_down.svg", "checked": "check.svg"},
    "clear":   {"normal": "sort_clear.svg"},
    "copy":    {"normal": ("clipboard.svg", "#3b82f6")},
    "filters": {"normal": "filter_funnel.svg", "checked": "not_filter_funnel.svg"},
    "export":  {"normal": "excel.svg"},
}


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


class MainFullDemoWindow(QMainWindow):
    # =============================================================================
    # ---- VENTANA DE DEMOSTRACIÓN
    # =============================================================================
    def __init__(self):
        super().__init__()

        #--------------------------------------------------------
        # PARAMETROS INICIALES
        #--------------------------------------------------------

        self.setWindowTitle("Full Demo - PowerGrid - 20260819 - HaeppyComplements")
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

        #--------------------------------------------------------
        # DISEÑO DE LA VENTANA
        #--------------------------------------------------------
        
        # --- Ventana principal
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Tablas - PowerGrid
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
            filter_row_height=26,
            stretch_last_section=False,
        )
        # Iconos del menu del encabezado parametrizables.
        self.grid.set_menu_icons(MENU_ICON_CONFIG)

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

        layout.addWidget(self.grid)

        # --- Barra de estado: filas, consultas SQL y estilo activo ---
        self.status = QLabel()
        self.statusBar().addPermanentWidget(self.status)

        # --- Menu de opciones + barra de acciones rapidas ---
        self._definir_menu()

        self._update_status()
        self.showMaximized()

    # ============================== MENÚS ==============================
    def _definir_menu(self):
        """Barra de menú completa: Archivo, Acciones, Estilos y Ayuda."""
        optionmenu = self.menuBar()

        # --------------------- Menú Archivo ---------------------
        m_archivo = QMenu("&Archivo", self)
        optionmenu.addMenu(m_archivo)

        self.ma_reload = QAction("&Recargar datos", self)
        self.ma_reload.triggered.connect(self._reload_data)
        self.ma_clear = QAction("&Limpiar filtros", self)
        self.ma_clear.triggered.connect(self._clear_filters)
        self.ma_salir = QAction("&Salir", self)
        self.ma_salir.setShortcut(QKeySequence.StandardKey.Quit)
        self.ma_salir.triggered.connect(self.close)

        m_archivo.addAction(self.ma_reload)
        m_archivo.addAction(self.ma_clear)
        m_archivo.addSeparator()
        m_archivo.addAction(self.ma_salir)

        # --------------------- Menú Acciones ---------------------
        m_acciones = QMenu("&Acciones")
        optionmenu.addMenu(m_acciones)

        self.ma_addrow = QAction("&Nueva fila", self)
        self.ma_addrow.triggered.connect(self._add_row)
        self.ma_removerow = QAction("&Eliminar fila", self)
        self.ma_removerow.triggered.connect(self._delete_row)

        self.ma_filterrow = QAction("&Fila de filtros", self)
        self.ma_filterrow.setCheckable(True)
        self.ma_filterrow.setChecked(self.grid.is_filter_visible())
        self.ma_filterrow.triggered.connect(self._toggle_filter_row)

        self.ma_detallegrid = QAction("&Permitir extender detalle", self)
        self.ma_detallegrid.setCheckable(True)
        self.ma_detallegrid.setChecked(self.grid.is_expandable())
        self.ma_detallegrid.triggered.connect(self._toggle_expandable)

        self.ma_copydata = QAction("&Copiar datos", self)
        self.ma_copydata.triggered.connect(self._copy_data)
        self.ma_exportexcel = QAction("&Exportar a Excel", self)
        self.ma_exportexcel.triggered.connect(self._export_excel)

        m_acciones.addAction(self.ma_addrow)
        m_acciones.addAction(self.ma_removerow)
        m_acciones.addSeparator()
        m_acciones.addAction(self.ma_filterrow)
        m_acciones.addAction(self.ma_detallegrid)
        m_acciones.addSeparator()
        m_acciones.addAction(self.ma_copydata)
        m_acciones.addAction(self.ma_exportexcel)

        # --------------------- Menú Estilos (radio exclusivo) ---------------------
        m_style = QMenu("&Estilos")
        optionmenu.addMenu(m_style)

        self._style_actions = {}
        grp_style = QActionGroup(self)
        grp_style.setExclusive(True)

        for nombre, clave in (("Gris moderno", "modern_gray"),
                              ("Azul moderno", "modern_blue"),
                              ("Teal moderno", "modern_teal"),
                              ("Azul oscuro", "dark_blue"),
                              ("Azul violaceo", "violaceo_blue")):
            act = QAction(f"&{nombre}", self)
            act.setCheckable(True)
            self._style_actions[clave] = act
            act.triggered.connect(
                lambda _checked=False, k=clave: self._apply_style(k))
            grp_style.addAction(act)
            m_style.addAction(act)
   
        """
        for nombre in ("teal_green_style", "violaceo_blue_style"):
            act = QAction(f"&{nombre}", self)
            act.setCheckable(True)
            self._style_actions[nombre] = act
            act.triggered.connect(
                lambda _checked=False, n=nombre: self._apply_style_file(n))
            grp_style.addAction(act)
            m_style.addAction(act)
        """

        # El preset "moderno" (default_style.qss) es el que se carga por defecto.
        self._style_actions["modern_gray"].setChecked(True)

        # --------------------- Menú Ayuda ---------------------
        m_ayuda = QMenu("&Ayuda")
        optionmenu.addMenu(m_ayuda)
        ma_acercade = QAction("&Acerca de...", self)
        ma_acercade.triggered.connect(self._about)
        m_ayuda.addAction(ma_acercade)

        # --------------------- Barra de acciones rápidas ---------------------
        toolbar = QToolBar("Acciones rápidas", self)
        toolbar.setMovable(False)
        toolbar.addAction(self.ma_reload)
        toolbar.addSeparator()
        toolbar.addAction(self.ma_addrow)
        toolbar.addAction(self.ma_removerow)
        toolbar.addSeparator()
        toolbar.addAction(self.ma_filterrow)
        toolbar.addAction(self.ma_detallegrid)
        toolbar.addSeparator()
        toolbar.addAction(self.ma_copydata)
        toolbar.addAction(self.ma_exportexcel)
        self.addToolBar(toolbar)

    # ============================ ACCIONES ============================
    def _reload_data(self):
        """Recarga los documentos desde la base (lazy loading en vivo)."""
        rows = self._fetch_docs()
        self.grid.load_data(rows)
        self.grid.clear_filters()
        self._update_status()
        self.statusBar().showMessage(
            f"Datos recargados desde la base: {len(rows)} filas", 3500)

    def _clear_filters(self):
        self.grid.clear_filters()
        self._update_status()
        self.statusBar().showMessage("Filtros eliminados", 2500)

    def _add_row(self):
        """Nueva fila: appendRow(None) rellena fecha de hoy, 0.00 y False."""
        self.grid.add_row()
        self._update_status()
        self.statusBar().showMessage("Fila agregada al final", 2500)

    def _delete_row(self):
        if self.grid.table_view.currentIndex().isValid():
            self.grid.delete_selected_row()
            self._update_status()
            self.statusBar().showMessage("Fila eliminada", 2500)
        else:
            self.statusBar().showMessage("Seleccione una fila para eliminar", 2500)

    def _toggle_filter_row(self):
        self.grid.toggle_filters()
        self.ma_filterrow.setChecked(self.grid.is_filter_visible())
        self._update_status()
        self.statusBar().showMessage(
            f"Fila de filtros {'visible' if self.grid.is_filter_visible() else 'oculta'}",
            2500)

    def _toggle_expandable(self):
        nuevo = not self.grid.is_expandable()
        self.grid.set_expandable(nuevo)
        self.ma_detallegrid.setChecked(nuevo)
        self.statusBar().showMessage(
            f"Detalle expandible {'activado' if nuevo else 'desactivado'}", 2500)

    def _copy_data(self):
        self.grid.copy_table()
        self.statusBar().showMessage(
            "Datos copiados al portapapeles (TSV: encabezados + filas visibles)", 3000)

    def _export_excel(self):
        ruta = self.grid.export_excel(save_dialog=True)
        if ruta:
            self.statusBar().showMessage(f"Exportado a Excel: {ruta}", 4000)

    def _apply_style(self, clave):
        """Aplica un preset de PowerGrid (moderno / clasico / oscuro)."""
        self._apply_style_all(clave)
        self._style_actions[clave].setChecked(True)
        self._update_status()

    def _apply_style_file(self, nombre):
        """Aplica un .qss propio de la carpeta PowerGrid/styles/."""
        path = os.path.join(STYLES_DIR, f"{nombre}.qss")
        if not os.path.exists(path):
            QMessageBox.warning(self, "Estilo", f"No existe el archivo:\n{path}")
            return
        self._apply_style_all(path)
        self._style_actions[nombre].setChecked(True)
        self._update_status()

    def _apply_style_all(self, source):
        """Aplica un estilo (clave de preset o ruta .qss) a la tabla principal
        y a las subtablas anidadas (nivel 1 y nivel 2)."""
        self.grid.set_style_preset(source)
        self.grid.sub_grid().set_style_preset(source)
        self.grid.sub_grid().sub_grid().set_style_preset(source)

    def _about(self):
        QMessageBox.about(
            self, "Acerca de PowerGrid",
            "<b>Full Demo - PowerGrid</b><br><br>"
            "Características demostradas:<br>"
            "• Filtros por caja y por menú contextual<br>"
            "• Resúmenes (sum, count)<br>"
            "• Subtablas con lazy loading en 2 niveles<br>"
            "• Exportación a Excel y copia al portapapeles<br>"
            "• 5 estilos intercambiables en caliente<br>"
            "• Iconos del menú del encabezado parametrizables<br>"
            "• Tipos de columna: texto, número, fecha y checkbox")

    def _update_status(self):
        """Barra de estado: filas visibles/totales, consultas SQL y estilo."""
        visibles = self.grid.proxy.rowCount()
        totales = self.grid.model.rowCount()
        estilo = self.grid.style_preset or "default_style"
        if isinstance(estilo, str) and os.sep in estilo:
            estilo = os.path.basename(estilo)
        self.status.setText(
            f"Filas: {visibles}/{totales} | "
            f"Consultas SQL: {self._queries} | Estilo: {estilo}")

    # ============================ Consultas SQL ============================
    def _fetch_docs(self):
        """Consulta inicial: SOLO los documentos, sin tocar transacciones."""
        self._queries += 1
        cur = self._conn.execute(Q_DOCS)
        # Columna checkbox "Sel": cada fila arranca sin marcar.
        return [list(r) + [False] for r in cur.fetchall()]

    def _load_employees(self, doc_key):
        """Loader nivel 1: empleados del documento (SQL agrupado por CEDULA)."""
        self._current_doc = doc_key
        self._queries += 1
        cur = self._conn.execute(Q_EMPLOYEES, (doc_key,))
        rows = [list(r) for r in cur.fetchall()]
        return rows

    def _load_concepts(self, cedula):
        """Loader nivel 2: conceptos del empleado dentro del documento actual."""
        self._queries += 1
        cur = self._conn.execute(Q_CONCEPTS, (self._current_doc, cedula))
        rows = [list(r) for r in cur.fetchall()]
        return rows    

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = MainFullDemoWindow()
    w.show()
    sys.exit(app.exec())