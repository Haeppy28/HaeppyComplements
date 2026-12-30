"""HTG-05 · Maqueta aislada con HaeppyTreeGrid y controles de PowerGrid."""
import sys
from pathlib import Path
from dataclasses import replace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
from types import SimpleNamespace
from copy import copy
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QFont, QDesktopServices, QActionGroup
from PySide6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout,
    QFileDialog, QMenu, QMessageBox)
from gallery.components.haeppytreegrid_format_demo import BudgetGrid, button, MUTED
from haeppycomplements.powergrid import ExcelExportConfig
from haeppycomplements.powergrid.features.excel_headers import headers
from haeppycomplements.powergrid.features.excel_styles import literal, paint
from haeppycomplements.powergrid.features.summaries import raw_summary, BAR_LABELS
from openpyxl import Workbook
from openpyxl.formatting.rule import DataBarRule

SCOPES = ["Árbol filtrado con ramas plegables", "Solo filas visibles", "Solo centros filtrados"]
MODES = {"typed":"Valores numéricos", "display":"Texto mostrado", "raw":"Datos originales"}
MONEY = '"$ "#,##0;-"$ "#,##0;"$ "0'


class ExportGrid(BudgetGrid):
    def __init__(self):
        super().__init__()
        self.demo_rules(True,80,"cell",True)
        self.scope = 0
        self.config = ExcelExportConfig(sheet_name="Centros de costo")

    def rows(self):
        if self.scope == 1:
            return self.visible_nodes()
        if self.scope == 2:
            return self.filtered_leaves()
        return list(self._walk(False))

    def keys(self):
        return [k for k in self.visual_order() if self.column_visible(k)]

    def write_book(self, path):
        if self._pending:
            self._apply_pending()
        cfg, keys, t = self.config, self.keys(), self.tokens()
        book = Workbook()
        sheet = book.active
        sheet.title = cfg.sheet_name
        sheet.sheet_view.showGridLines = False
        sheet.sheet_properties.outlinePr.summaryBelow = False
        snap = SimpleNamespace(tokens=t, headers=self._header_engine if cfg.include_multilevel_headers else None,
            keys=keys, frozen=self.frozen_count(), config=cfg, columns=self._columns,
            widths=[self.column_width(k) for k in keys], _key_index=self._index)
        start = headers(sheet,snap)
        rows = self.rows()
        for row,node in enumerate(rows,start):
            parents = self.get_path(node.id)[:-1] if self.scope != 2 else []
            dim = sheet.row_dimensions[row]
            dim.height = self.theme.row_height * .75
            if self.scope == 0:
                dim.outlineLevel = min(len(parents),7)
                dim.hidden = any(not p.expanded for p in parents)
                dim.collapsed = node.branch and not node.expanded
            background = ("#edf4ff" if not parents else "#f5f8fc") if node.branch else t["input_bg"]
            for j,key in enumerate(keys,1):
                col = self._index[key]
                c = sheet.cell(row,j)
                value = self.model.cell(node,col)
                fmt = self._conditional.resolve(*self._rule_args(node,col)) if cfg.include_conditional_formatting else None
                if cfg.value_mode == "display":
                    value = self.model.at(node).siblingAtColumn(col).data()
                elif cfg.value_mode == "typed" and value is not None and self._columns[col].type=="number":
                    if key=="5":
                        value /= 100
                        c.number_format = '0.00" "%'
                    else:
                        c.number_format = MONEY
                literal(c,value)
                paint(c,t,background,self.theme.text,self._columns[col].effective_alignment,
                      node.branch,fmt,"#e4ebf4",10.5)
                if col == 0:
                    align = copy(c.alignment)
                    align.indent = min(len(parents), 250)
                    c.alignment = align
                if col in self._progress and cfg.include_conditional_formatting and cfg.value_mode!="display":
                    bar = self._progress[col]
                    color = fmt.foreground if (fmt and fmt.foreground and bar.use_conditional_color) else bar.color
                    scale = 100 if cfg.value_mode=="typed" else 1
                    sheet.conditional_formatting.add(c.coordinate,DataBarRule(start_type="num",
                        start_value=bar.minimum/scale,end_type="num",end_value=bar.maximum/scale,
                        color=color.lstrip("#"),showValue=bar.show_value))
        if cfg.include_summary and self.summary_visible():
            row = start+len(rows)
            sheet.row_dimensions[row].height = 26
            for j,key in enumerate(keys,1):
                col = self._index[key]
                c = sheet.cell(row,j)
                op = self.summary_op(key)
                if op:
                    value = raw_summary(op,self._columns[col],self.model.values.cache(col),self._scope_rows)
                    if cfg.value_mode == "display":
                        value = BAR_LABELS[op]+" "+self.summary_value(key)
                    elif cfg.value_mode == "typed":
                        c.number_format = '"'+BAR_LABELS[op]+' "#,##0'
                    literal(c,value)
                paint(c,t,t["summary_bg"],t["muted"],self._columns[col].effective_alignment,True)
        book.save(path)
        book.close()

    def choose(self,key,value):
        if key=="scope":
            self.scope=value
        else:
            self.config=replace(self.config,**{key:value})
        self.report()

    def options(self,menu):
        def choices(key,items,current):
            group = QActionGroup(menu)
            for value,title in items:
                a = menu.addAction(title)
                a.setCheckable(True)
                a.setChecked(value==current)
                group.addAction(a)
                a.triggered.connect(lambda _,v=value:self.choose(key,v))
        choices("scope",enumerate(SCOPES),self.scope)
        menu.addSeparator()
        choices("value_mode",MODES.items(),self.config.value_mode)
        menu.addSeparator()
        for key,title in [("include_multilevel_headers","Encabezados multinivel"),
                          ("include_conditional_formatting","Colores y barras de progreso"),
                          ("include_summary","Incluir resumen de la tabla"),
                          ("freeze_headers","Inmovilizar encabezados"),
                          ("freeze_columns","Inmovilizar columnas congeladas"),
                          ("open_file","Abrir al guardar")]:
            a=menu.addAction(title)
            a.setCheckable(True)
            a.setChecked(getattr(self.config,key))
            a.triggered.connect(lambda checked,k=key:self.choose(k,checked))
        menu.addSeparator()
        menu.addAction("Exportar a Excel…",self.export)

    def build_options_menu(self):
        menu=super().build_options_menu()
        first=menu.actions()[0]
        action=menu.addAction("Exportar a Excel…",self.export)
        menu.insertAction(first,action)
        sub=QMenu("Opciones de Excel",menu)
        sub.setObjectName("PowerGridOptionsMenu")
        sub.setStyleSheet("QMenu#PowerGridOptionsMenu::indicator:checked {background:#2563eb; border:2px solid #dbeafe; border-radius:4px;}")
        self.options(sub)
        menu.insertMenu(first,sub)
        menu.insertSeparator(first)
        return menu

    def build_column_menu(self,col):
        menu=super().build_column_menu(col)
        menu.act_export.setVisible(True)
        menu.act_export.triggered.connect(self.export)
        return menu

    def export(self):
        path,_ = QFileDialog.getSaveFileName(self,"Exportar a Excel","Centros de costo.xlsx","Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            self.write_book(path)
            if self.config.open_file and not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
                QMessageBox.warning(self,"Excel","El archivo se guardó, pero no se pudo abrir.")
        except Exception as error:
            QMessageBox.warning(self,"Excel",str(error))


class Preview(Gallery):
    def _choose_demo(self,event):
        pass

    def _show_demo(self,number):
        self.resize(1450,990)
        self.caption.setText("Prototipo visual   ·   HTG-05")
        self.heading.setText("HaeppyTreeGrid")
        a,b = self.nav_items["PowerGrid"],self.nav_items["HaeppyTreeGrid"]
        active = a.styleSheet()
        a.setStyleSheet(b.styleSheet())
        b.setStyleSheet(active)
        for item in self.nav_items.values():
            item.setToolTip("")
            item.unsetCursor()
            item.mousePressEvent=lambda e:None
        page = QWidget()
        self.tabs.addTab(page,"Vista previa")
        self.setup(page)

    def setup(self, page):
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
        g.report=self.report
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
        self.details.setText(SCOPES[g.scope]+"   ·   "+MODES[g.config.value_mode])
        rows=g.rows()
        self.count.setText(f"{len(rows)} filas de datos   ·   {len(g.keys())} columnas")
        scope="Total filtrado" if g.summary_scope().value=="filtered" else "Total general"
        if not g.config.include_summary or not g.summary_visible():
            scope="Sin resumen"
        if scope != "Sin resumen":
            scope += f" ({len(g._scope_rows)} centros)"
        self.note.setText("Menú azul de la tabla  ›  Opciones de Excel      ·      "+scope+
                          ("      ·      Abrir al guardar" if g.config.open_file else ""))

if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(),"setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = Preview()
    window.setAttribute(Qt.WA_DontShowOnScreen,CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            window.grab().save(str(HERE.with_suffix(".png")))
            g = window.grid
            g.write_book(HERE.with_name("treegrid_excel_sample.xlsx"))
            menu = g.build_options_menu()
            options = next(a.menu() for a in menu.actions() if a.menu())
            options.ensurePolished()
            options.resize(options.sizeHint())
            ok = options.grab().save(str(HERE.with_name("treegrid_excel_menu.png")))
            app.exit(0 if ok else 1)
        QTimer.singleShot(500,capture)
    sys.exit(app.exec())
