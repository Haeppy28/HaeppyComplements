"""HTG-02 · Edición y distribución en memoria."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QCheckBox, QWidget, QVBoxLayout, QHBoxLayout
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, ColumnDef
from .haeppytreegrid_demo import (
    Cells, dataset, money, percent, BASE, HEADERS, button, combo, MUTED,
)


def two_largest(leaves):
    return sum(sorted((n.data["4"] for n in leaves), reverse=True)[:2])


class Editor(Cells):
    def paint_value(self, painter, rect, index):
        grid = self.parent().tree
        node = index.internalPointer()
        if grid.marks and index.column() == 3 and grid.is_cell_modified(node.id,"3"):
            painter.fillRect(rect.adjusted(0, 1, 0, -1), QColor("#fff3d8"))
            painter.fillRect(rect.left(), rect.top()+2, 3, rect.height()-4, QColor("#ed9a20"))
        super().paint_value(painter, rect, index)


class EditGrid(HaeppyTreeGrid):
    delegate_type = Editor
    marks = True
    allocation = True

    def __init__(self):
        allocation = True
        defs = []
        for i,title in enumerate(HEADERS[allocation]):
            numeric = i >= 2 and not (allocation and i == 2)
            pct = i == 5 or allocation and i == 3
            defs.append(ColumnDef(str(i),title,type="number" if numeric else "text",
                hideable=i!=0, width=[284,103,167,161,165,204][i], min_width=85,
                stretch=i==5, is_key=i==1,
                summary="count" if not i else "sum" if numeric and i!=5 else None,
                format=("#,##0.00" if pct else "#,##0") if numeric else None,
                display_formatter=(percent if pct else money) if numeric else None))
        defs[3].editable = True
        defs[3].required = True
        defs[3].minimum = 0
        defs[3].maximum = 100
        super().__init__(defs, searchable=False, editable=True, track_changes=True)
        self.set_aggregation("3", "sum")
        self.set_aggregation("4", "sum")
        self.set_calculated_column("4",lambda n: BASE*round(n.data["3"]*100)//10000,
                                   depends_on=["3"])
        self.set_global_validator(lambda leaves: not leaves or
            sum(round(n.data["3"]*100) for n in leaves)==10000 or "El total debe ser 100 %.")

    def _consolidate(self,rows):
        super()._consolidate(rows)
        m = self.model
        for node,data in m.totals.items():
            parent = m.parents[node]
            divisor = m.totals[parent]["3"] if parent else 100
            data["5"] = 100*data["3"]/divisor if divisor else 0
        m.branches.set_rows(list(m.totals.values()))

    def _sync_records(self, changed):
        for parent in {self.model.parents[n] for n in changed}:
            if parent is None:
                continue
            total = sum(n.data["3"] for n in parent.children)
            for leaf in parent.children:
                leaf.data["5"] = 100*leaf.data["3"]/total if total else 0
        super()._sync_records(changed)

    def summary_value(self,key):
        result = super().summary_value(key)
        if self._scope_rows and self.summary_op(key) not in (None,"distinct","count"):
            if key=="5" or self.allocation and key=="3":
                result += " %"
        return result


class EditDemo:
    def __init__(self,tabs,page,panel,label):
        self.tabs = tabs
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,20,0,0)
        layout.setSpacing(12)
        border = "background:white;border:1px solid #d5dfec;border-radius:9px;"
        box = panel(layout, style=border)
        layout.setStretch(0,1)
        top = QHBoxLayout()
        box.addLayout(top)
        label(top,"Distribución de nómina","font-size:19px;font-weight:600;")
        label(top,"   Base  " + money(BASE),MUTED)
        top.addStretch()
        self.editable = QCheckBox("Permitir edición")
        self.marked = QCheckBox("Marcar cambios")
        for cb in (self.editable,self.marked):
            cb.setStyleSheet("color:#25446a;spacing:6px;padding:4px;")
            cb.setChecked(True)
            top.addWidget(cb)
        button(top,"Restablecer","Recuperar datos iniciales",self.reset)
        g = self.grid = EditGrid()
        tools = QHBoxLayout()
        box.addLayout(tools)
        tools.addWidget(g.input,1)
        g.input.show()
        g.input.setPlaceholderText("Buscar por centro de costo o código…")
        label(tools,"Valor asignado por rama",MUTED)
        self.calc = combo(tools,["Suma de centros","Dos mayores importes"],212)
        button(tools,"Expandir todo","Expandir",g.expand_all)
        button(tools,"Contraer todo","Contraer",g.collapse_all)
        box.addWidget(g,1)
        self.validation = label(box,"")
        controls = panel(layout,True,14,border)
        self.count = label(controls,"","font-weight:600;")
        self.detail = label(controls,"",MUTED)
        controls.addStretch()
        self.revert = button(controls,"Revertir fila","Recuperar el valor de la fila seleccionada",self.undo_row)
        self.discard = button(controls,"Descartar","Deshacer todo el lote",self.discard_all)
        self.accept = button(controls,"Confirmar","Aceptar en memoria",self.confirm)
        self.accept.setStyleSheet("QPushButton{background:#2563eb;color:white;border-radius:6px;padding:7px 14px;font-weight:600;} QPushButton:disabled{background:#e2e9f4;color:#7386a0;}")
        g.model.dataChanged.connect(self.update_status)
        g.changesChanged.connect(self.update_status)
        g.errorsChanged.connect(self.update_status)
        g.selectionChanged.connect(self.update_status)
        g.reloadRequested.connect(self.reset)
        self.calc.currentIndexChanged.connect(self.set_formula)
        self.editable.toggled.connect(self.options)
        self.marked.toggled.connect(self.options)
        self.reset()
        g.set_cell_value("1010","3",22)
        g.set_cell_value("1020","3",13)
        g.select_node("1010")
        self.update_status()
        for title,rows in [
            ("Propiedades",[("Edición opcional","La columna Distribución admite de 0 a 100 con dos decimales. Los padres son de solo lectura."),
            ("Validación del lote","Se evalúan las nueve hojas, incluso las ocultas. Solo se confirma al completar el 100 %."),
            ("Agregación personalizada","Dos mayores importes suma las dos asignaciones más altas entre las hojas de cada rama. El resumen conserva la suma de todas las hojas del alcance elegido.")]),
            ("Ejemplo",[("Comparar","La vista inicia con Norte de 20 a 22 % y Sur de 15 a 13 %. Selecciona una fila para comparar su valor con el original."),
            ("Editar","Haz doble clic en Distribución o pulsa F2. Cambia Norte a 25 y luego Sur a 10. Intro aplica y Esc cancela la edición."),
            ("Confirmar","La confirmación actualiza la referencia en memoria. Restablecer recupera los datos iniciales y descarta cualquier cambio.")])]:
            tab = QWidget()
            self.tabs.addTab(tab,title)
            col = QVBoxLayout(tab)
            for heading,body in rows:
                label(col,heading,"font-size:18px;font-weight:600;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()

    def options(self):
        self.grid.set_editable(self.editable.isChecked())
        self.grid.marks = self.marked.isChecked()
        self.grid.view.viewport().update()

    def set_formula(self,index):
        self.grid.set_aggregation("4",two_largest if index else "sum")
        self.update_status()

    def reset(self):
        g = self.grid
        g.clear_filters()
        g.sort_by("0",None)
        g.reset_columns()
        g.set_nodes([dataset(True)])
        g.select_node("1010")
        self.update_status()

    def undo_row(self):
        node = self.grid.get_selected_node()
        if node:
            self.grid.revert_node(node.id)

    def discard_all(self):
        self.grid.revert_changes()

    def confirm(self):
        self.grid.accept_changes()

    def update_status(self,*args):
        g = self.grid
        leaves = g.model.records
        points = sum(round(n.data["3"]*100) for n in leaves)
        diff = BASE*(10000-points)//10000
        msg = ("Faltan " if diff>0 else "Exceso de ")+money(abs(diff)) if diff else "Distribución completa"
        color,bg = ("#a32f3b","#fff0f1") if diff else ("#126b51","#eaf8f2")
        self.validation.setStyleSheet(f"font-size:15px;color:{color};background:{bg};border-radius:6px;padding:9px 12px;")
        self.validation.setText(f"{msg}     ·     {percent(points/100)} asignado en total" + ("     ·     Ajusta el total al 100 % para confirmar." if diff else ""))
        changes = g.changed_nodes()
        n = g.get_selected_node()
        self.count.setText("1 cambio" if len(changes)==1 else f"{len(changes)} cambios")
        self.detail.setText(f"{n.text}    {percent(g.original_value(n.id,'3'))}  →  {percent(n.data['3'])}" if n in changes else "Doble clic en Distribución para editar")
        self.revert.setEnabled(n in changes)
        self.discard.setEnabled(bool(changes))
        self.accept.setEnabled(bool(changes) and not g.has_errors())
