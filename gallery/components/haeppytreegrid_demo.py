"""HTG-01. The allocation editor and indicators belong to the Gallery."""
from PySide6.QtCore import Qt, QRectF, QTimer, QLocale
from PySide6.QtGui import QColor, QPainter, QPixmap, QIcon, QPen
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLineEdit,
    QAbstractItemView, QDoubleSpinBox, QCheckBox)
from haeppycomplements.haeppytreegrid import (HaeppyTreeGrid, TreeNode, SearchMode,
                                              SummaryScope, ColumnDef)
from haeppycomplements.haeppytreegrid.model import GridModel
from haeppycomplements.haeppytreegrid.delegate import GridDelegate
from haeppycomplements.haeppytree.search import fold
from haeppycomplements.haeppytree.icons import glyph
from haeppycomplements.powergrid.ui.paging_bar import button, combo, MUTED


BUDGET = [
    ("10", "Dirección comercial", [
        ("1010", "Regional Norte", 320, 256, 20),
        ("1020", "Regional Sur", 240, 252, 15),
        ("1030", "Regional Centro", 180, 126, 10)]),
    ("20", "Operaciones", [
        ("2010", "Distribución", 270, 216, 18),
        ("2020", "Logística", 190, 114, 12),
        ("2030", "Mantenimiento", 90, 72, 5)]),
    ("30", "Administración", [
        ("3010", "Talento humano", 120, 96, 8),
        ("3020", "Finanzas", 100, 85, 7),
        ("3030", "Tecnología", 90, 63, 5)]),
]
HEADERS = [
    ["Centro de costo", "Código", "Presupuesto", "Ejecutado", "Saldo", "Ejecución"],
    ["Centro de costo", "Código", "Cuenta", "Distribución", "Valor asignado", "% del grupo"],
]
BASE = 120_000_000


def money(value):
    return ("−" if value < 0 else "") + "$ " + f"{abs(value):,.0f}".replace(",", ".")


def percent(value):
    return f"{value:.2f}".replace(".", ",") + " %"


def cost_icon():
    pix = QPixmap(40,40)
    pix.fill(Qt.transparent)
    pix.setDevicePixelRatio(2)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#6282ac"),1.25))
    p.drawRoundedRect(QRectF(4,2,12,16),2,2)
    for y in (6,10,14):
        p.drawLine(7,y,13,y)
    p.end()
    return QIcon(pix)


def dataset(allocation):
    groups = []
    for code, name, records in BUDGET:
        leaves = []
        total = sum(row[4] for row in records)
        for key,text,budget,spent,share in records:
            if allocation:
                data = {"1":key,"2":"510506","3":share,"4":BASE*share//100,"5":100*share/total}
            else:
                data = {"1":key,"2":budget*1000000,"3":spent*1000000,
                        "4":(budget-spent)*1000000,"5":100*spent/budget}
            leaves.append(TreeNode(key,text,data=data,icon=cost_icon()))
        groups.append(TreeNode(code,name,leaves,expanded=True,data={"1":code}))
    return TreeNode("01","Grupo Andina",groups,expanded=True,data={"1":"01"})


class ExampleModel(GridModel):
    def flags(self,index):
        flags = super().flags(index)
        if self.owner.allocation and index.column()==3 and not index.internalPointer().branch:
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self,index,value,role=Qt.EditRole):
        if role != Qt.EditRole or not self.flags(index) & Qt.ItemIsEditable or not 0<=value<=100:
            return False
        node = index.internalPointer()
        node.data["3"] = value
        node.data["4"] = BASE*round(value*100)//10000
        siblings = self.parents[node].children
        total = sum(n.data["3"] for n in siblings)
        for n in siblings:
            n.data["5"] = 100*n.data["3"]/total if total else 0
        self.values.set_rows([self.record(n) for n in self.records])
        self.owner._refresh()
        self.dataChanged.emit(index,index)
        return True


class Cells(GridDelegate):
    def createEditor(self,parent,opt,index):
        editor = QDoubleSpinBox(parent)
        editor.setLocale(QLocale("es_CO"))
        editor.setRange(0,100)
        editor.setSuffix(" %")
        editor.setButtonSymbols(QDoubleSpinBox.NoButtons)
        editor.setAlignment(Qt.AlignRight)
        editor.setStyleSheet("background:white;border:1px solid #2563eb;border-radius:4px;padding:3px;")
        return editor

    def setEditorData(self,editor,index):
        editor.setValue(index.data(Qt.EditRole))
        editor.selectAll()

    def setModelData(self,editor,model,index):
        editor.interpretText()
        model.setData(index,editor.value())

    def paint_value(self,p,r,index):
        model = index.model()
        n,col = index.internalPointer(),index.column()
        text = index.data()
        color = "#193453" if col!=1 else "#576e8b"
        right = col >= 2 and not (model.owner.allocation and col == 2)
        box = r.adjusted(11,0,-12,0)
        if col==5:
            ratio = model.cell(n,5) or 0
            color = "#bc3541" if ratio>100 else "#205abc"
            width = max(0,box.width()-79)
            bar = QRectF(box.left(),r.center().y()-3,width,7)
            p.setRenderHint(p.RenderHint.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#dde6f2"))
            p.drawRoundedRect(bar,3,3)
            bar.setWidth(width*min(ratio/100,1))
            p.setBrush(QColor("#e06269" if ratio>100 else "#5288ee"))
            p.drawRoundedRect(bar,3,3)
        elif col==4 and not model.owner.allocation and (model.cell(n,4) or 0)<0:
            color = "#bc3541"
        elif col==3 and model.owner.allocation and not n.branch:
            color = "#215ecb"
            p.setPen(QColor("#b4cff8"))
            p.drawLine(box.right()-63,box.bottom()-6,box.right(),box.bottom()-6)
        if col==1 and model.owner.query and model.owner.query in fold(text) and model.owner.mode!=SearchMode.FILTER:
            p.fillRect(box.left(),r.center().y()-10,p.fontMetrics().horizontalAdvance(text),21,QColor("#cce4ff"))
        p.setPen(QColor(color))
        p.drawText(box,Qt.AlignVCenter | (Qt.AlignRight if right else Qt.AlignLeft),
                   p.fontMetrics().elidedText(text,Qt.ElideRight,box.width()))


class ExampleGrid(HaeppyTreeGrid):
    model_type = ExampleModel
    delegate_type = Cells

    def __init__(self,allocation):
        self.allocation = allocation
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
        super().__init__(defs,searchable=False)
        self.view.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        for col in defs:
            if col.summary=="sum":
                self.set_aggregation(col.key,"sum")

    def _consolidate(self,rows):
        super()._consolidate(rows)
        m = self.model
        for node,data in m.totals.items():
            if self.allocation:
                parent = m.parents[node]
                divisor = m.totals[parent]["3"] if parent else 100
                data["5"] = 100*data["3"]/divisor if divisor else 0
            else:
                data["5"] = 100*data["3"]/data["2"] if data["2"] else 0
        m.branches.set_rows(list(m.totals.values()))

    def summary_value(self,key):
        result = super().summary_value(key)
        if self._scope_rows and self.summary_op(key) not in (None,"distinct","count"):
            if key=="5" or self.allocation and key=="3":
                result += " %"
        return result


class TreeGridDemo:
    def __init__(self,tabs,page,panel,label):
        self.tabs = tabs
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,20,0,0)
        box = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        head = QHBoxLayout()
        box.addLayout(head)
        self.title = label(head,"","font-size:19px;font-weight:600;")
        head.addStretch()
        label(head,"Ejemplo",MUTED)
        self.example = combo(head,["Centros de costo","Distribución contable"],202)
        button(head,"Expandir todo","Desplegar todas las ramas",lambda:self.grid.expand_all())
        button(head,"Contraer todo","Cerrar todas las ramas",lambda:self.grid.collapse_all())
        bar = QHBoxLayout()
        box.addLayout(bar)
        self.search = QLineEdit()
        self.search.addAction(glyph("search"),QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.setStyleSheet("QLineEdit{border:1px solid #cdd9e8;border-radius:6px;padding:8px;color:#193453;} QLineEdit:focus{border-color:#2563eb;}")
        self.search.textChanged.connect(lambda text:self.grid.search(text))
        self.search.setPlaceholderText("Buscar por centro de costo o código…")
        bar.addWidget(self.search,1)
        self.search.show()
        self.mode = combo(bar,[m.value for m in (SearchMode.FILTER_HIGHLIGHT,SearchMode.FILTER,SearchMode.HIGHLIGHT)],185)
        self.mode.currentTextChanged.connect(lambda mode:self.grid.set_search_mode(mode))
        checks = QCheckBox("Casillas")
        checks.setStyleSheet("color:#25446a;spacing:6px;padding:4px;")
        checks.toggled.connect(lambda value:self.grid.set_checkable(value))
        bar.addWidget(checks)
        button(bar,"Restablecer","Restaurar datos y columnas",self.reset)
        self.box = box
        self.grid = None
        self.checks = checks
        self.hint = label(box,"",MUTED)
        self.example.currentIndexChanged.connect(self.reset)
        self.reset()
        for title,items in [
            ("Propiedades",[("Jerarquía","La primera columna permanece en la primera posición. Las demás admiten cambio de orden, ancho y visibilidad."),
            ("Búsqueda y casillas","Los tres modos de HaeppyTree mantienen las rutas. Las casillas incluyen también a los descendientes ocultos."),
            ("Cálculos","Cada rama consolida sus hojas una sola vez. El menú fijo alterna entre Total filtrado y Total general. Marcar o contraer no modifica los importes.")]),
            ("Ejemplo",[("Centros de costo","Selecciona el operador menor que en Saldo y escribe 0. Regional Sur supera su presupuesto en $ 12.000.000."),
            ("Distribución contable","Cambia Regional Norte de 20 a 25 y luego Regional Sur de 15 a 10. El resumen muestra primero el exceso y luego el equilibrio."),
            ("Datos de prueba","La aplicación define las fórmulas y la validación. Restablecer o cambiar de ejemplo descarta los cambios en memoria.")])]:
            tab = QWidget()
            self.tabs.addTab(tab,title)
            col = QVBoxLayout(tab)
            for name,body in items:
                label(col,name,"font-weight:600;font-size:18px;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()

    def reset(self):
        if self.grid:
            self.grid.hide()
            self.grid.deleteLater()
        mode = bool(self.example.currentIndex())
        self.title.setText("Distribución de nómina" if mode else "Presupuesto por centro de costo")
        self.grid = g = ExampleGrid(mode)
        self.box.insertWidget(2,g,1)
        g.set_search_mode(self.mode.currentText())
        g.set_checkable(self.checks.isChecked())
        self.search.clear()
        g.checkableChanged.connect(self.sync_checks)
        g.searchChanged.connect(self.sync_search)
        g.filtersChanged.connect(self.update_info)
        g.summaryScopeChanged.connect(self.update_info)
        g.checkedNodesChanged.connect(self.update_info)
        g.model.dataChanged.connect(self.update_info)
        g.reloadRequested.connect(self.reload_data)
        self.reload_data()

    def sync_checks(self,value):
        self.checks.blockSignals(True)
        self.checks.setChecked(value)
        self.checks.blockSignals(False)
        self.update_info()

    def sync_search(self,text,matches):
        self.search.blockSignals(True)
        self.search.setText(text)
        self.search.blockSignals(False)
        self.update_info()

    def reload_data(self):
        g = self.grid
        text = self.search.text()
        g.set_nodes([dataset(g.allocation)])
        g.select_node("1010" if g.allocation else "1020")
        if text:
            g.search(text)
        self.update_info()

    def update_info(self,*args):
        g = self.grid
        if not g.get_nodes():
            return
        root = g.get_nodes()[0]
        details = ["Total filtrado" if g.summary_scope()==SummaryScope.FILTERED else "Total general",
                   f"{len(g.filtered_leaves())} de {root.total} centros"]
        if g.checks:
            details.append(f"{root.marked} marcados")
        if g.allocation:
            diff = BASE-sum(n.data["4"] for n in g.model.records)
            note = ("Pendiente " if diff>0 else "Exceso ")+money(abs(diff)) if diff else "Distribución completa"
            details.extend(["Base "+money(BASE),note])
        else:
            details.append("Global · clic derecho en un título para filtrar por valores.")
        self.hint.setText("    ·    ".join(details))
