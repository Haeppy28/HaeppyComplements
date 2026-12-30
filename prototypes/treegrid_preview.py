"""HTG-01. Demostración en memoria sobre HaeppyTree."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, label, panel
from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.features.summaries import compute_summary
from PySide6.QtGui import QActionGroup
from haeppycomplements.haeppytree import HaeppyTree, TreeNode, SearchMode, TreeStyle
from haeppycomplements.haeppytree.model import TreeModel
from haeppycomplements.haeppytree.delegate import TreeDelegate
from haeppycomplements.haeppytree.search import fold
from haeppycomplements.powergrid.ui.paging_bar import button, combo, MUTED
from PySide6.QtCore import Qt, QModelIndex, QRectF, QTimer, QLocale
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap, QIcon, QPen
from PySide6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout,
    QAbstractItemView, QTreeView, QDoubleSpinBox, QStyle, QCheckBox, QMenu)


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
    return ("−" if value < 0 else "") + "$ " + f"{abs(value):,}".replace(",", ".")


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


def dataset():
    groups = []
    for code, name, records in BUDGET:
        leaves = [TreeNode(key, text, data=[budget*1000000, spent*1000000, share*100],
                           icon=cost_icon()) for key,text,budget,spent,share in records]
        groups.append(TreeNode(code,name,leaves,expanded=True))
    return TreeNode("01","Grupo Andina",groups,expanded=True)


def recalc(node):
    if node.branch:
        node.data = [sum(values) for values in zip(*(recalc(c) for c in node.children))]
    for child in node.children:
        child.parent_points = node.data[2]
    return node.data


def values(n, allocation):
    budget, spent, points = n.data
    if allocation:
        parent_points = getattr(n,"parent_points",10000)
        share = 100*points/parent_points if parent_points else 0
        return [n.text,n.id,"" if n.branch else "510506",points/100,
                BASE*points//10000,share]
    return [n.text,n.id,budget,spent,budget-spent,100*spent/budget if budget else 0]


def display(n, col, allocation):
    value = values(n,allocation)[col]
    if isinstance(value,str):
        return value
    return percent(value) if col == 5 or (allocation and col == 3) else money(value)


class GridModel(TreeModel):
    allocation = False

    def columnCount(self,parent=QModelIndex()):
        return 6

    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.column() > 0 else super().rowCount(parent)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if self.allocation and section==5 and role==Qt.ToolTipRole:
            return "Porcentaje sobre el total de la rama superior"
        if orientation == Qt.Horizontal and role == Qt.DisplayRole and 0 <= section < 6:
            return HEADERS[self.allocation][section]

    def data(self,index,role=Qt.DisplayRole):
        if not index.isValid() or not index.column():
            return super().data(index,role)
        n = index.internalPointer()
        if role == Qt.DisplayRole:
            return display(n,index.column(),self.allocation)
        if role == Qt.EditRole:
            return n.data[2]/100
        if role == Qt.ToolTipRole and self.flags(index) & Qt.ItemIsEditable:
            return "Doble clic para editar el porcentaje"

    def flags(self,index):
        flags = super().flags(index)
        if self.allocation and index.column()==3 and not index.internalPointer().branch:
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self,index,value,role=Qt.EditRole):
        if role != Qt.EditRole or not self.flags(index) & Qt.ItemIsEditable or not 0 <= value <= 100:
            return False
        n = index.internalPointer()
        n.data[2] = round(value*100)
        recalc(self.roots[0])
        self.dataChanged.emit(index,index)
        self.owner.view.viewport().update()
        return True


class Cells(TreeDelegate):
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

    def paint(self,p,opt,index):
        n, col = index.internalPointer(), index.column()
        r = opt.rect
        model = index.model()
        selected = opt.state & QStyle.State_Selected
        p.save()
        if selected:
            p.fillRect(r,QColor("#e9f1ff"))
        elif n.branch:
            p.fillRect(r,QColor("#edf4ff" if not model.parents[n] else "#f5f8fc"))
        if col == 0:
            super().paint(p,opt,index)
        else:
            font = QFont(opt.font)
            font.setPixelSize(14)
            font.setWeight(QFont.DemiBold if n.branch else QFont.Normal)
            p.setFont(font)
            text = index.data()
            color = "#193453" if col!=1 else "#576e8b"
            right = col >= 2 and not (model.allocation and col == 2)
            box = r.adjusted(11,0,-12,0)
            if col==5:
                ratio = values(n,model.allocation)[5]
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
            elif col==4 and not model.allocation and n.data[0]<n.data[1]:
                color = "#bc3541"
            elif col==3 and model.allocation and not n.branch:
                color = "#215ecb"
                p.setPen(QColor("#b4cff8"))
                p.drawLine(box.right()-63,box.bottom()-6,box.right(),box.bottom()-6)
            if col==1 and model.owner.query and model.owner.query in fold(text) and model.owner.mode!=SearchMode.FILTER:
                p.fillRect(box.left(),r.center().y()-10,p.fontMetrics().horizontalAdvance(text),21,QColor("#cce4ff"))
            p.setPen(QColor(color))
            p.drawText(box,Qt.AlignVCenter | (Qt.AlignRight if right else Qt.AlignLeft),
                       p.fontMetrics().elidedText(text,Qt.ElideRight,box.width()))
        p.setPen(QColor("#e4ebf4"))
        p.drawLine(r.bottomLeft(),r.bottomRight())
        p.restore()


class GridControls(PowerGrid):
    """PowerGrid processes the nine leaf records; the tree renders their paths."""
    filtered = True
    included = None

    def __init__(self, page, allocation):
        self.page = page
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
        super().__init__(defs,summary=True,freeze_menu=False,debounce_ms=150)
        self._table.setFocusPolicy(Qt.NoFocus)
        self._table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._header.setFirstSectionMovable(False)
        self._header.sectionMoved.connect(self.keep_first)
        self._header.sectionResized.connect(self.align)
        self._header.geometriesChanged.connect(self.align)
        self._table.horizontalScrollBar().valueChanged.connect(self.align)
        self.filtersChanged.connect(page.refresh)
        self.stateChanged.connect(self.changed)
        self.last_sort = None

    def keep_first(self,*args):
        if self._header.visualIndex(0):
            self._header.moveSection(self._header.visualIndex(0),0)
        self.align()

    def changed(self,*args):
        if self.page.grid is not self:
            return
        self.align()
        if self.sort_state()!=self.last_sort:
            self.last_sort = self.sort_state()
            self.page.refresh()

    def align(self,*args):
        if self.page.grid is not self:
            return
        source = self._header
        target = self.page.tree.view.header()
        for pos in range(6):
            col = source.logicalIndex(pos)
            target.moveSection(target.visualIndex(col),pos)
            target.setSectionHidden(col,source.isSectionHidden(col))
            if not source.isSectionHidden(col):
                target.resizeSection(col,source.sectionSize(col))
        self.page.tree.view.horizontalScrollBar().setValue(source.offset())
        target.setOffset(source.offset())

    def summary_value(self,key):
        if self.included is None:
            return super().summary_value(key)
        op = self.summary_op(key)
        if not op:
            return ""
        col = int(key)
        rows = [i for i,r in enumerate(self.rows()) if not self.filtered or r["1"] in self.included]
        result = compute_summary(op,self._columns[col],self._model.cache(col),rows,
                                 self.row_count(),len(rows)!=self.row_count())
        if rows and op not in ("count","distinct") and (col==5 or self.allocation and col==3):
            result += " %"
        return result

    def build_column_menu(self,col):
        menu = super().build_column_menu(col)
        self.phase_actions(menu)
        return menu

    def phase_actions(self,menu):
        for action in menu.actions():
            if "Excel" in action.text() or "ongelar" in action.text():
                action.setVisible(False)

    def build_options_menu(self):
        menu = super().build_options_menu()
        self.phase_actions(menu)
        t = self.page.tree
        menu.addSeparator()
        group = QActionGroup(menu)
        for filtered,name in [(True,"Total filtrado"),(False,"Total general")]:
            action = menu.addAction(name)
            group.addAction(action)
            action.setCheckable(True)
            action.setChecked(self.filtered==filtered)
            action.triggered.connect(lambda _,f=filtered:self.scope(f))
        menu.addSeparator()
        menu.addAction("Expandir todo",t.expand_all)
        menu.addAction("Contraer todo",t.collapse_all)
        menu.addAction("Ocultar casillas" if t.checks else "Mostrar casillas",self.page.checks.toggle)
        menu.addAction("Recargar datos",self.page.reload_data)
        return menu

    def show_options_menu(self):
        menu = self.build_options_menu()
        self._options_popup = menu
        menu.popup(self._options_anchor(menu.sizeHint().width()))

    def scope(self,filtered):
        self.filtered = filtered
        self.page.refresh()

    def has_filters(self):
        return super().has_filters() or bool(self.page.tree.query)

    def clear_filters(self):
        super().clear_filters()
        self.page.tree.clear_search()
        self.page.refresh()

    def copy_table(self,only_visible=True):
        t = self.page.tree
        cols = self._visible_logicals()
        lines = ["\t".join(HEADERS[self.allocation][c] for c in cols)]
        def collect(n,depth):
            if t.view.isRowHidden(t.model.rows[n],t.model.at(t.model.parents[n])):
                return
            line = [display(n,c,self.allocation) for c in cols]
            lines.append("    "*depth+"\t".join(line))
            if n.expanded:
                for child in n.children:
                    collect(child,depth+1)
        collect(t.get_nodes()[0],0)
        QApplication.clipboard().setText("\n".join(lines))


class Preview(Gallery):
    def _choose_demo(self,event):
        pass

    def _show_demo(self,number):
        self.resize(1420,940)
        self.heading.setText("HaeppyTreeGrid")
        self.caption.setText("Prototipo visual   ·   HTG-01")
        a,b = self.nav_items["PowerGrid"],self.nav_items["HaeppyTreeGrid"]
        active = a.styleSheet()
        a.setStyleSheet(b.styleSheet())
        a.setToolTip("")
        a.unsetCursor()
        b.setStyleSheet(active)
        self.nav_items["HaeppyTree"].mousePressEvent = lambda e: None
        page = QWidget()
        self.tabs.addTab(page,"Vista previa")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,20,0,0)
        box = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        head = QHBoxLayout()
        box.addLayout(head)
        self.title = label(head,"","font-size:19px;font-weight:600;")
        head.addStretch()
        label(head,"Ejemplo",MUTED)
        self.example = combo(head,["Centros de costo","Distribución contable"],202)
        tree = self.tree = HaeppyTree(searchable=False,checkable=False,show_counts=False,style=TreeStyle(row_height=31))
        v = tree.view
        model = tree.model = GridModel(tree)
        v.setModel(model)
        # El área activa de la casilla solo existe en la columna jerárquica.
        original_press = v.mousePressEvent
        def press(event):
            if v.indexAt(event.position().toPoint()).column() > 0:
                QTreeView.mousePressEvent(v,event)
            else:
                original_press(event)
        v.mousePressEvent = press
        v.selectionModel().currentChanged.connect(tree._current)
        v.setItemDelegate(Cells(v))
        v.setSelectionBehavior(QAbstractItemView.SelectRows)
        v.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        v.setExpandsOnDoubleClick(False)
        h = v.header()
        h.setSectionsClickable(True)
        h.setSectionsMovable(True)
        h.setFirstSectionMovable(False)
        h.setMinimumSectionSize(85)
        h.setStretchLastSection(False)
        v.setHeaderHidden(True)
        v.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        v.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        button(head,"Expandir todo","Desplegar todas las ramas",tree.expand_all)
        button(head,"Contraer todo","Cerrar todas las ramas",tree.collapse_all)
        bar = QHBoxLayout()
        box.addLayout(bar)
        tree.input.setPlaceholderText("Buscar por centro de costo o código…")
        bar.addWidget(tree.input,1)
        tree.input.show()
        self.mode = combo(bar,[m.value for m in (SearchMode.FILTER_HIGHLIGHT,SearchMode.FILTER,SearchMode.HIGHLIGHT)],185)
        self.mode.currentTextChanged.connect(tree.set_search_mode)
        checks = QCheckBox("Casillas")
        checks.setStyleSheet("color:#25446a;spacing:6px;padding:4px;")
        checks.toggled.connect(tree.set_checkable)
        bar.addWidget(checks)
        button(bar,"Restablecer","Restaurar datos y columnas",self.reset)
        self.box = box
        self.grid = None
        self.busy = False
        self.checks = checks
        self.empty = label(box,"Sin coincidencias. Prueba con otro filtro.",MUTED)
        self.empty.setStyleSheet(MUTED+"background:white;")
        self.empty.setAlignment(Qt.AlignCenter)
        self.hint = label(box,"",MUTED)
        tree.searchChanged.connect(self.refresh)
        tree.checkedNodesChanged.connect(self.update_info)
        checks.toggled.connect(self.update_info)
        model.dataChanged.connect(lambda a,b,*args:self.tree_changed() if a.column()==3 else None)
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
        t = self.tree
        if self.grid:
            self.tree.setParent(self)
            self.empty.setParent(self)
            self.grid.hide()
            self.grid.deleteLater()
            self.grid = None
        t.clear_search()
        mode = self.example.currentIndex()
        self.title.setText("Distribución de nómina" if mode else "Presupuesto por centro de costo")
        t.model.allocation = bool(mode)
        self.grid = GridControls(self,bool(mode))
        self.box.insertWidget(2,self.grid,1)
        body = QVBoxLayout(self.grid._table.viewport())
        body.setContentsMargins(0,0,0,0)
        body.addWidget(t)
        body.addWidget(self.empty)
        self.reload_data()
        t.select_node("1020" if not mode else "1010")
        QTimer.singleShot(40,self.grid.align)

    def reload_data(self):
        self.expanded = None
        text = self.tree.input.text()
        root = dataset()
        recalc(root)
        self.tree.set_nodes([root])
        if text:
            self.tree.search(text)
        self.tree_changed()

    def tree_changed(self,*args):
        root = self.tree.get_nodes()[0]
        recalc(root)
        self.leaves = [n for group in root.children for n in group.children]
        self.leaves.sort(key=lambda n:n.id)
        self.grid.set_rows([dict(zip(self.grid.column_keys(),values(n,self.grid.allocation)))
                            for n in self.leaves])
        self.refresh()

    def refresh(self,*args):
        t,g = self.tree,self.grid
        if not g or self.busy or not t.get_nodes():
            return
        self.busy = True
        try:
            self.apply_filters(t,g)
        finally:
            self.busy = False

    def apply_filters(self,t,g):
        root = t.get_nodes()[0]
        recalc(root)
        allowed = {row["1"] for row in g.visible_rows()}
        if t.query and t.mode!=SearchMode.HIGHLIGHT:
            matches = set(t.matches)
            allowed &= {n.id for n in self.leaves if matches.intersection(t.get_path(n.id))}
        g.included = allowed
        visible = {a for key in allowed for a in t.get_path(key)}
        filtering = bool(g._proxy.has_active_filters() or (t.query and t.mode!=SearchMode.HIGHLIGHT))
        if filtering and self.expanded is None:
            self.expanded = t.before[0] if t.query else [n.id for n in t.model.nodes.values() if n.expanded]
        if g.filtered:
            for group in root.children:
                group.data = [sum(n.data[i] for n in group.children if n.id in allowed) for i in range(3)]
            root.data = [sum(n.data[i] for n in root.children) for i in range(3)]
            for group in root.children:
                group.parent_points = root.data[2]
        order = g.sort_state()
        def sort_key(n):
            return values(n,g.allocation)[int(order[0])] if order else n.id
        parents = [root]+root.children
        if any(sorted(n.children,key=sort_key,reverse=bool(order and order[1]=="desc"))!=n.children for n in parents):
            current = t.get_selected_node()
            expanded = [n.id for n in parents if n.expanded]
            for n in parents:
                n.children.sort(key=sort_key,reverse=bool(order and order[1]=="desc"))
            t.model.load([root])
            t._expand_ids(expanded)
            if current:
                t.view.setCurrentIndex(t.model.at(current))
        for node in t.model.nodes.values():
            t.view.setRowHidden(t.model.rows[node],t.model.at(t.model.parents[node]),node not in visible)
        if filtering:
            t._expand_ids([n.id for n in parents if n in visible])
        elif self.expanded is not None:
            t._expand_ids(self.expanded)
            self.expanded = None
        self.empty.setVisible(not allowed)
        t.setVisible(bool(allowed))
        t.view.viewport().update()
        g.align()
        g._update_summaries()
        self.update_info()

    def update_info(self,*args):
        t,g = self.tree,self.grid
        if not g or not t.get_nodes():
            return
        root = t.get_nodes()[0]
        details = ["Total filtrado" if g.filtered else "Total general",f"{len(g.included or [])} de {root.total} centros"]
        if t.checks:
            details.append(f"{root.marked} marcados")
        if g.allocation:
            points = sum(n.data[2] for n in self.leaves)
            diff = BASE*(10000-points)//10000
            note = ("Pendiente " if diff>0 else "Exceso ")+money(abs(diff)) if diff else "Distribución completa"
            details.extend(["Base "+money(BASE),note])
        else:
            details.append("Clic derecho en un título para filtrar por valores.")
            details[-1] = "Global · " + details[-1].lower()
        self.hint.setText("    ·    ".join(details))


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
            window.example.setCurrentIndex(1)
            QTimer.singleShot(300,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("treegrid_preview_distribution.png"))) else 1))
        QTimer.singleShot(500,capture)
    sys.exit(app.exec())
