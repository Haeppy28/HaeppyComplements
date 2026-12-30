from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from .haeppytreegrid_format_demo import BudgetGrid, button, MUTED
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig
from haeppycomplements.haeppytreegrid.excel_hierarchy import export_nodes
from haeppycomplements.haeppytreegrid.excel_menu import SCOPES, MODES

MONEY = '"$ "#,##0;-"$ "#,##0;"$ "0'


class ExportGrid(BudgetGrid):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Centros de costo")
        self.demo_rules(True,80,"cell",True)
        self.set_excel_config(TreeExcelExportConfig(sheet_name="Centros de costo"))

    def _excel_value(self,key,value,fmt,config):
        if config.value_mode=="typed" and value is not None and self.column_def(key).type=="number":
            if key=="5":
                return value/100, '0.00" "%', 100
            return value,MONEY,1
        return value,fmt,1


class ExcelDemo:
    def __init__(self,tabs,page,panel,label):
        self.tabs=tabs
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,18,0,0)
        box = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        box.setSpacing(10)
        g = self.grid = ExportGrid()
        g.collapse_node("30")
        top=QHBoxLayout()
        box.addLayout(top)
        label(top,"Presupuesto por centro de costo","font-size:20px;font-weight:600;color:#132e51;")
        top.addStretch()
        button(top,"Expandir todo","Abrir todas las ramas",g.expand_all)
        button(top,"Contraer todo","Cerrar todas las ramas",g.collapse_all)
        row=QHBoxLayout()
        box.addLayout(row)
        row.addWidget(g.input,1)
        g.input.show()
        g.input.setPlaceholderText("Buscar centro o código…")
        button(row,"Ver sobregiros","Filtrar saldos negativos",lambda:g.set_filter("4","lt","0"))
        button(row,"Limpiar filtros","Restaurar los centros",g.clear_filters)
        box.addWidget(g,1)
        foot=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        info=QHBoxLayout()
        foot.addLayout(info)
        label(info,"Excel","background:#e2f5ed;color:#13704a;font-weight:700;padding:6px 11px;border-radius:5px;")
        self.details=label(info,"","font-size:15px;color:#163560;font-weight:600;")
        info.addStretch()
        self.count=label(info,"",MUTED)
        self.note=label(foot,"",MUTED)
        g.excelConfigChanged.connect(self.report)
        g.exportFailed.connect(self.note.setText)
        g.exportWarning.connect(self.note.setText)
        for signal in (g.filtersChanged,g.searchChanged,g.nodeExpanded,g.nodeCollapsed,
                       g.summaryScopeChanged,g.stateChanged):
            signal.connect(self.report)
        self.report()
        for title,items in [
            ("Propiedades",[("Alcance","El árbol filtrado incluye los centros de las ramas contraídas. Solo filas visibles los excluye del libro. Solo centros filtrados genera una lista sin ramas."),
             ("Valores","Valores numéricos permite operar con importes y porcentajes. Texto mostrado conserva la representación de pantalla. Datos originales conserva la escala de los valores de origen."),
             ("Resumen","La fila final usa el alcance de la barra de resumen. Puede incluir centros ocultos. El archivo contiene los valores calculados al exportar.")]),
            ("Ejemplo",[("Probar el esquema","Abre el menú azul de la tabla y elige Exportar a Excel. Despliega Administración en el libro. Comprueba que el total general sigue siendo $ 1.600.000.000."),
             ("Comparar alcances","En Opciones de Excel elige Solo filas visibles y vuelve a exportar. Los tres centros de Administración quedarán fuera del archivo."),
             ("Comprobar los filtros","Pulsa Ver sobregiros. Con Total filtrado, el saldo en el resumen es −$ 12.000.000. Cambia a Total general desde el menú de la tabla.")])]:
            tab=QWidget()
            self.tabs.addTab(tab,title)
            col=QVBoxLayout(tab)
            for name,body in items:
                label(col,name,"font-size:18px;font-weight:600;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()

    def report(self,*args):
        g=self.grid
        self.details.setText(SCOPES[g.get_excel_config().scope]+"   ·   "+MODES[g.get_excel_config().value_mode])
        rows=export_nodes(g,g.get_excel_config().scope)
        columns=sum(g.column_visible(k) for k in g.column_keys())
        if g.get_excel_config().scope=="leaves" and g.get_excel_config().include_path:
            columns+=max((len(g.get_path(n.id))-1 for n in rows),default=0)
        self.count.setText(f"{len(rows)} filas de datos   ·   {columns} columnas")
        scope="Total filtrado" if g.summary_scope().value=="filtered" else "Total general"
        if not g.get_excel_config().include_summary or not g.summary_visible():
            scope="Sin resumen"
        if scope != "Sin resumen":
            scope += f" ({len(g._scope_rows)} centros)"
        self.note.setText("Menú azul de la tabla  ›  Opciones de Excel      ·      "+scope+
                          ("      ·      Abrir al guardar" if g.get_excel_config().open_file else ""))
