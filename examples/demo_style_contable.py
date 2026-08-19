"""
Demo - PowerGrid con estilo personalizado via archivo .qss.

Muestra como usar el nuevo parametro style con el archivo style_contable.qss
y los metodos load_style_from_file() y set_style().

Ejecutar: python ejemplos/example_style/demo_style_contable.py
"""

import sys
import os
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QWidget,
    QPushButton, QHBoxLayout, QLabel, QMessageBox, QGroupBox, QAbstractItemView
)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from haeppycomplements.powergrid import setup_table, ColumnDef

"""
===================================================
Definición basica de columnas para PowerGrid
===================================================

HEADERS = [
    ColumnDef("Codigo",   type="text",     width=100, editable=True),
    ColumnDef("Fecha",    type="date",     width=120, editable=True,
              filter_operator=">="),
    ColumnDef("Doc.",     type="text",     width=110, editable=True),
    ColumnDef("Tercero",  type="text",     width=140, editable=True),
    ColumnDef("Debito",   type="number",   width=110, editable=True, summary="sum",
              format="$#,##0.00",
              filter_operator=">=",
              foreground=lambda r: "#28a745" if r[4] and float(r[4]) > 1000 else None),
    ColumnDef("Credito",  type="number",   width=110, editable=True, summary="sum",
              format="$#,##0.00",
              filter_operator=">=",
              foreground=lambda r: "#dc3545" if r[5] and float(r[5]) > 1000 else None),
    ColumnDef("Estado",   type="combo",    width=120, editable=True,
              items=["Aprobado", "Anulado", "En Proceso", "Pendiente"]),
    ColumnDef("Sel",      type="checkbox", width=60),
]
"""

HEADERS = [
    ColumnDef("Codigo",      type="text",     width=100, editable=True, summary="count"),
    ColumnDef("Fecha",       type="date",     width=120, editable=True, filter_operator=">="),
    ColumnDef("Doc.",        type="text",     width=110, editable=True),
    ColumnDef("Tercero",     type="text",     width=140, editable=True),
    ColumnDef("Debito",      type="number",   width=110, editable=True, summary="sum",
              format="$#,##0.00", filter_operator=">=",
              foreground=lambda r: "#28a745" if r[4] and float(r[4]) > 1000 else None),
    ColumnDef("Credito",     type="number",   width=110, editable=True, summary="sum",
              format="$#,##0.00", filter_operator=">=",
              foreground=lambda r: "#dc3545" if r[5] and float(r[5]) > 1000 else None),
    ColumnDef("Estado",      type="combo",    width=120, editable=True,
              items=["Aprobado", "Anulado", "En Proceso", "Pendiente"]),
    ColumnDef("Sel",         type="checkbox", width=60, checkable=True),
    ColumnDef("Cuenta",      type="text",     width=120, editable=True),
    ColumnDef("CentroCosto", type="text",     width=120, editable=True),
    ColumnDef("Proyecto",    type="text",     width=120, editable=True),
    ColumnDef("Usuario",     type="text",     width=120, editable=True),
    ColumnDef("Moneda",      type="combo",    width=100, editable=True,
              items=["COP", "USD", "EUR"]),
    ColumnDef("TasaCambio",  type="number",   width=100, editable=True, format="#,##0.00",
              summary = "avg", filter_operator=">="),
    ColumnDef("Observacion", type="text",     width=500, editable=True),
]

"""
===================================================
Definición basica de datos para PowerGrid
===================================================

DATA = [
    ["DOC-001", "15/01/2024", "Factura 001",  "Cliente A",    1500.00, 0.00,    "Aprobado",  True],
    ["DOC-002", "16/01/2024", "Factura 002",  "Proveedor B",  0.00,    2300.50, "En Proceso", False],
    ["DOC-003", "17/01/2024", "Nota Debito",  "Cliente C",    500.75,  0.00,    "Anulado",   True],
    ["DOC-004", "18/01/2024", "Factura 003",  "Cliente A",    3200.00, 0.00,    "Aprobado",  False],
    ["DOC-005", "19/01/2024", "Recibo",       "Proveedor D",  0.00,    1200.00, "En Proceso", False],
    ["DOC-006", "20/01/2024", "Factura 004",  "Cliente E",    4500.00, 0.00,    "Aprobado",  True],
]
"""
DATA = [
    ["DOC-002","16/01/2024","Factura 002","Proveedor B",0.00,2300.50,"En Proceso",False,"2205","CC02","Proyecto Y","user2","USD",3900.0,"Compra insumos"],
    ["DOC-003","17/01/2024","Nota Debito","Cliente C",500.75,0.00,"Anulado",False,"4130","CC03","Proyecto Z","user3","COP",1.0,"Reversión"],
    ["DOC-004","18/01/2024","Factura 003","Cliente A",3200.00,0.00,"Aprobado",False,"4130","CC01","Proyecto X","user1","EUR",4500.0,"Venta exportación"],
    ["DOC-005","19/01/2024","Recibo","Proveedor D",0.00,1200.00,"En Proceso",False,"2205","CC02","Proyecto Y","user2","COP",1.0,"Pago servicios"],
    ["DOC-006","20/01/2024","Factura 004","Cliente E",4500.00,0.00,"Aprobado",True,"4130","CC04","Proyecto W","user4","USD",3900.0,"Venta internacional"],
    ["DOC-007","21/01/2024","Factura 005","Cliente F",0.00,800.00,"Pendiente",False,"2205","CC05","Proyecto V","user5","COP",1.0,"Pendiente aprobación"],
    ["DOC-008","22/01/2024","Factura 006","Cliente G",2100.00,0.00,"Aprobado",False,"4130","CC06","Proyecto U","user6","EUR",4500.0,"Venta regional"],
    ["DOC-009","23/01/2024","Factura 007","Proveedor H",0.00,950.00,"En Proceso",False,"2205","CC07","Proyecto T","user7","COP",1.0,"Compra materiales"],
    ["DOC-010","24/01/2024","Factura 008","Cliente I",1800.00,0.00,"Aprobado",False,"4130","CC08","Proyecto S","user8","USD",3900.0,"Venta nacional"],
    ["DOC-011","25/01/2024","Factura 009","Cliente J",0.00,3000.00,"Pendiente",False,"2205","CC09","Proyecto R","user9","COP",1.0,"Pago proveedores"],
    ["DOC-012","26/01/2024","Factura 010","Cliente K",2700.00,0.00,"Aprobado",True,"4130","CC10","Proyecto Q","user10","EUR",4500.0,"Venta exportación"],
    ["DOC-013","27/01/2024","Factura 011","Proveedor L",0.00,1100.00,"En Proceso",False,"2205","CC11","Proyecto P","user11","COP",1.0,"Compra equipos"],
    ["DOC-014","28/01/2024","Factura 012","Cliente M",3500.00,0.00,"Aprobado",False,"4130","CC12","Proyecto O","user12","USD",3900.0,"Venta internacional"],
    ["DOC-015","29/01/2024","Factura 013","Cliente N",0.00,700.00,"Pendiente",False,"2205","CC13","Proyecto N","user13","COP",1.0,"Pago pendiente"],
    ["DOC-016","30/01/2024","Factura 014","Cliente O",2200.00,0.00,"Aprobado",False,"4130","CC14","Proyecto M","user14","EUR",4500.0,"Venta regional"],
    ["DOC-017","31/01/2024","Factura 015","Proveedor P",0.00,1250.00,"En Proceso",False,"2205","CC15","Proyecto L","user15","COP",1.0,"Compra servicios"],
    ["DOC-018","01/02/2024","Factura 016","Cliente Q",3100.00,0.00,"Aprobado",False,"4130","CC16","Proyecto K","user16","USD",3900.0,"Venta nacional"],
    ["DOC-019","02/02/2024","Factura 017","Cliente R",0.00,950.00,"Pendiente",False,"2205","CC17","Proyecto J","user17","COP",1.0,"Pago proveedores"],
    ["DOC-020","03/02/2024","Factura 018","Cliente S",2800.00,0.00,"Aprobado",True,"4130","CC18","Proyecto I","user18","EUR",4500.0,"Venta exportación"],
    ["DOC-021","04/02/2024","Factura 019","Proveedor T",0.00,1350.00,"En Proceso",False,"2205","CC19","Proyecto H","user19","COP",1.0,"Compra equipos"],
    ["DOC-022","05/02/2024","Factura 020","Cliente U",4000.00,0.00,"Aprobado",True,"4130","CC20","Proyecto G","user20","USD",3900.0,"Venta internacional"],
    ["DOC-023","06/02/2024","Factura 021","Cliente V",0.00,850.00,"Pendiente",False,"2205","CC21","Proyecto F","user21","COP",1.0,"Pago pendiente"],
    ["DOC-024","07/02/2024","Factura 022","Cliente W",2600.00,0.00,"Aprobado",True,"4130","CC22","Proyecto E","user22","EUR",4500.0,"Venta regional"],
    ["DOC-025","08/02/2024","Factura 023","Proveedor X",0.00,1450.00,"En Proceso",False,"2205","CC23","Proyecto D","user23","COP",1.0,"Compra servicios"],
    ["DOC-026","09/02/2024","Factura 024","Cliente Y",3300.00,0.00,"Aprobado",True,"4130","CC24","Proyecto C","user24","USD",3900.0,"Venta nacional"],
    ["DOC-027","10/02/2024","Factura 025","Cliente Z",0.00,1050.00,"Pendiente",False,"2205","CC25","Proyecto B","user25","COP",1.0,"Pago proveedores"],
    ["DOC-028","11/02/2024","Factura 026","Cliente AA",2500.00,0.00,"Aprobado",True,"4130","CC26","Proyecto A","user26","EUR",4500.0,"Venta regional"],
    ["DOC-029","12/02/2024","Factura 027","Proveedor BB",0.00,1550.00,"En Proceso",False,"2205","CC27","Proyecto Z","user27","COP",1.0,"Compra servicios"],
    ["DOC-030","13/02/2024","Factura 028","Cliente CC",3700.00,0.00,"Aprobado",True,"4130","CC28","Proyecto Y","user28","USD",3900.0,"Venta nacional"],
    ["DOC-031","14/02/2024","Factura 029","Cliente DD",0.00,1150.00,"Pendiente",False,"2205","CC29","Proyecto X","user29","COP",1.0,"Pago proveedores"],
    ["DOC-032","15/02/2024","Factura 030","Cliente EE",2900.00,0.00,"Aprobado",True,"4130","CC30","Proyecto W","user30","EUR",4500.0,"Venta exportación"],
]

SUBTABLE_HEADERS = [
    ColumnDef("Cuenta", type="text", width= 80),
    ColumnDef("Debito", type= "number", width=110, format="#,##0.00"),
    ColumnDef("Credito", type= "number", width=110, format="#,##0.00")
]

SUBTABLE_DATA = {
    0: [["Cuenta 2205", "0.00", "2300.50"],   ["Cuenta 1105", "2300.50", "0.00"]],
    1: [["Cuenta 1105", "3200.00", "0.00"],   ["Cuenta 1305", "0.00", "3200.00"]],
    2: [["Cuenta 1105", "0.00", "1200.00"],   ["Cuenta 2205", "1200.00", "0.00"]],
}

STYLE_APP = """
        QWidget {
            background-color: #F3F4F6;
            font-family: "Segoe UI", sans-serif;
        }
        QPushButton {
            background: #3B5394;
            border: 0.5px solid #E8E6E6;
            border-radius: 2px;
            padding: 3px 6px;
            font-family: "Segoe UI";
            font-size: 8pt;
            color: #ffffff;
        }
        QPushButton:hover {
            background: #4764B2;
        }
        QGroupBox {
            color: Black;
            font-family: "Segoe UI", sans-serif;
        }
        QLabel{
            color: Black;
            font-family: "Segoe UI", sans-serif;
        }
    """



class DemoStyleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PowerGrid - Demo Style desde .qss")
        self.setGeometry(100, 100, 1400, 800)
        

        central = QWidget()
        central.setStyleSheet(STYLE_APP)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Ruta al archivo .qss (en el mismo directorio que este script)
        #qss_path = os.path.join(os.path.dirname(__file__), "style_contable.qss")
        qss_path = "ejemplos/example_style/default_style_v1.qss"

        # Toolbar
        toolbar = QHBoxLayout()

        btn_filt = QPushButton("Toggle Filtros")
        btn_filt.clicked.connect(self._toggle_filters)
        toolbar.addWidget(btn_filt)

        btn_add = QPushButton("Agregar Fila")
        btn_add.clicked.connect(self._add_row)
        toolbar.addWidget(btn_add)

        btn_del = QPushButton("Eliminar Fila")
        btn_del.clicked.connect(self._del_row)
        toolbar.addWidget(btn_del)

        btn_data = QPushButton("Ver Datos")
        btn_data.clicked.connect(self._show_data)
        toolbar.addWidget(btn_data)

        btn_default = QPushButton("Estilo Default")
        btn_default.clicked.connect(self._restore_default)
        toolbar.addWidget(btn_default)

        btn_load = QPushButton("Recargar .qss")
        btn_load.clicked.connect(lambda: self.grid.load_style_from_file(qss_path))
        toolbar.addWidget(btn_load)

        toolbar.addStretch()

        # Panel de opciones
        dyn = QGroupBox("Cambiar estilo dinamicamente")
        dyn_l = QHBoxLayout()

        btn_exp = QPushButton("Toggle Expandibles")
        btn_exp.clicked.connect(self._toggle_expand)
        dyn_l.addWidget(btn_exp)
        
        btn_blue = QPushButton("Header Azul")
        btn_blue.clicked.connect(self._style_blue_header)
        dyn_l.addWidget(btn_blue)

        btn_green = QPushButton("Header Verde")
        btn_green.clicked.connect(self._style_green_header)
        dyn_l.addWidget(btn_green)

        btn_dark = QPushButton("Modo Oscuro")
        btn_dark.clicked.connect(self._style_dark)
        dyn_l.addWidget(btn_dark)

        dyn_l.addStretch()
        dyn.setLayout(dyn_l)

        # Tabla usando el nuevo parametro style
        # Cargamos el estilo directamente desde el archivo .qss
        self.grid = setup_table(
            columns=HEADERS,
            data=DATA,
            parent=central,
            filters=True,
            filters_position="top",
            filter_type="both",
            filter_visible=True,
            summaries=["sum", "count"],
            summaries_position="bottom",
            editable=True,
            sortable=True,
            resizable=True,
            zebra=True,
            stretch_last_section=False,
            header_height=12,
            row_height= 28,
            filter_row_height=28,
            edit_triggers = QAbstractItemView.EditTrigger.AnyKeyPressed | QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed,
            # Aplicamos el estilo desde el archivo .qss
            # usando el metodo load_style_from_file
        )
        #self.grid.load_style_from_file(qss_path)

        # Status
        self.status = QLabel("Listo | 6 filas | 8 columnas | Estilo: style_contable.qss")
        self.grid.set_subtable_data(SUBTABLE_DATA, SUBTABLE_HEADERS)
        
        # Ensamblar
        layout.addLayout(toolbar)
        layout.addWidget(dyn)
        layout.addWidget(self.grid)
        layout.addWidget(self.status)

        self.showMaximized()

    def _add_row(self):
        self.grid.add_row()
        self._update_status()

    def _del_row(self):
        self.grid.delete_selected_row()
        self._update_status()

    def _show_data(self):
        data = self.grid.get_data()
        text = f"Total filas: {len(data)}\n\n"
        for i, row in enumerate(data[:8]):
            text += f"Fila {i+1}: {row[:5]}...\n"
        if len(data) > 8:
            text += f"... y {len(data)-8} mas"
        QMessageBox.information(self, "Datos", text)

    def _style_blue_header(self):
        """Cambia solo el header a azul en caliente."""
        self.grid.set_style("""
            PowerTableView QHeaderView::section {
                background-color: #0066cc;
                color: white;
                padding: 6px 4px;
                border: 1px solid #0055aa;
                font-weight: bold;
            }
            PowerTableView QTableView::item:selected {
                background-color: #cce5ff;
                color: #004085;
            }
            PowerTableView SummaryBar {
                background-color: #cce5ff;
                border-top: 2px solid #0066cc;
            }
        """)
        self.status.setText("Estilo: Header Azul (set_style)")

    def _style_green_header(self):
        """Cambia solo el header a verde en caliente."""
        self.grid.set_style("""
            PowerTableView QHeaderView::section {
                background-color: #28a745;
                color: white;
                padding: 6px 4px;
                border: 1px solid #1e7e34;
                font-weight: bold;
            }
            PowerTableView QTableView::item:selected {
                background-color: #d4edda;
                color: #155724;
            }
            PowerTableView SummaryBar {
                background-color: #d4edda;
                border-top: 2px solid #28a745;
            }
        """)
        self.status.setText("Estilo: Header Verde (set_style)")

    def _style_dark(self):
        """Modo oscuro en caliente."""
        self.grid.set_style("""
            PowerTableView {
                background-color: #2d2d2d;
            }
            PowerTableView QTableView {
                background-color: #1e1e1e;
                gridline-color: #444;
                color: #e0e0e0;
                font-family: "Segoe UI", sans-serif;
            }
            PowerTableView QHeaderView::section {
                background-color: #333;
                color: #e0e0e0;
                padding: 6px;
                border: 1px solid #555;
                font-weight: bold;
            }
            PowerTableView QTableView::item:selected {
                background-color: #264f78;
                color: white;
            }
            PowerTableView QTableView::item:hover {
                background-color: #2a2d2e;
            }
            PowerTableView QTableView::item:alternate {
                background-color: #252526;
            }
            PowerTableView QLineEdit {
                background-color: #3c3c3c;
                color: #e0e0e0;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 2px 4px;
            }
            PowerTableView QPushButton {
                background-color: #0e639c;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 4px 10px;
            }
            PowerTableView QPushButton:hover {
                background-color: #1177bb;
            }
            PowerTableView SummaryBar {
                background-color: #333;
                border-top: 2px solid #0e639c;
                color: #e0e0e0;
                font-weight: bold;
            }
        """)
        self.status.setText("Estilo: Modo Oscuro (set_style)")

    def _restore_default(self):
        """Restaura el estilo por defecto de PowerTableView."""
        self.grid.set_style(None)
        self.status.setText("Estilo: Default (set_style(None))")

    def _update_status(self):
        v = self.grid.proxy.rowCount()
        t = self.grid.model.rowCount()
        self.status.setText(f"Filas: {v}/{t} | Columnas: {len(HEADERS)}")

    def showEvent(self, event):
        super().showEvent(event)
        self._update_status()

    def _toggle_expand(self):
        nuevo = not self.grid.is_expandable()
        self.grid.set_expandable(nuevo)
        QMessageBox.information(
            self, "Expandibles",
            f"Sub-tablas {'activadas' if nuevo else 'desactivadas'}.\n"
            "Doble clic en fila para ver detalle."
        )
    def _toggle_filters(self):
        nuevo = not self.grid.is_filter_visible()
        self.grid.set_filter_visible(nuevo)   

            
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = DemoStyleWindow()
    w.show()
    sys.exit(app.exec())