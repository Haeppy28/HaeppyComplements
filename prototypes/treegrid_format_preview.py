"""HTG-03 · Maqueta aislada con HaeppyTreeGrid y controles de PowerGrid."""
import sys
from pathlib import Path
from dataclasses import replace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
from gallery.components.haeppytreegrid_demo import dataset, money, percent, button, combo, MUTED
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, ColumnDef
from haeppycomplements.haeppytreegrid.delegate import GridDelegate
from haeppycomplements.haeppytree.delegate import TreeView
from haeppycomplements.powergrid import ConditionalRule, ConditionalStyle, HeaderGroup, HeaderConfig
from haeppycomplements.powergrid.core.conditional_engine import ConditionalEngine
from haeppycomplements.powergrid.core.header_engine import HeaderEngine
from haeppycomplements.powergrid.ui.header import PowerHeader
from haeppycomplements.powergrid.ui.header_bands import HeaderBands
from PySide6.QtCore import Qt, QTimer, Signal, QRectF, QSignalBlocker
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QApplication, QAbstractItemView, QFrame, QCheckBox,
    QHBoxLayout, QVBoxLayout, QWidget, QSpinBox)


COLUMNS = [
    ("name","Centro de costo",260), ("1","Código",94),
    ("2","Presupuesto",150), ("3","Ejecutado",144), ("4","Saldo",145),
    ("5","Ejecución",155), ("forecast","Proyección",166),
    ("gap","Saldo previsto",150), ("lead","Responsable",144),
]
GROUPS = [
    HeaderGroup("org","Organización",children=[
        HeaderGroup("id","Identificación",["name","1"])]),
    HeaderGroup("control","Control presupuestal",children=[
        HeaderGroup("budget","Importes en COP",["2","3","4"]),
        HeaderGroup("progress","Avance",["5"])]),
    HeaderGroup("closing","Cierre del periodo",children=[
        HeaderGroup("estimate","Estimación en COP",["forecast","gap"]),
        HeaderGroup("manager","Seguimiento",["lead"])])
]


def sample():
    root = dataset(False)
    names = iter(["Ana López","Luis Díaz","María Pérez","Juan Ruiz","Diana Gil",
                  "Sofía Castro","Laura Mejía","Carlos Ríos","Sara Vélez"])
    for group in root.children:
        for leaf in group.children:
            data = leaf.data
            data["forecast"] = data["3"]*12//10
            data["gap"] = data["2"]-data["forecast"]
            data["lead"] = next(names)
    return root


class StyledCells(GridDelegate):
    def paint(self,p,opt,index):
        if index.column()==0:
            g = self.parent().tree
            node = index.internalPointer()
            if not node.branch:
                style = g.rules.resolve(g.model.values,g.model.positions[node],0)
                if style and style.background:
                    p.fillRect(opt.rect,QColor(style.background))
        super().paint(p,opt,index)

    def paint_value(self,p,r,index):
        g = self.parent().tree
        n = index.internalPointer()
        m = g.model
        col = index.column()
        key = g._columns[col].key
        style = g.rules.resolve(m.values,m.positions.get(n,0),col,m.totals.get(n))
        fg = "#193453" if key!="1" else "#57708d"
        if style:
            if style.background:
                p.fillRect(r.adjusted(0,0,0,-1),QColor(style.background))
            fg = style.foreground or fg
            if style.bold:
                font = p.font()
                font.setBold(True)
                p.setFont(font)
        box = r.adjusted(9,0,-10,0)
        if key=="5":
            bar = QRectF(box.left(),r.center().y()-3,max(0,box.width()-76),7)
            p.setRenderHint(p.RenderHint.Antialiasing)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#dce6f4"))
            p.drawRoundedRect(bar,3,3)
            bar.setWidth(bar.width()*min(1,(m.cell(n,col) or 0)/100))
            p.setBrush(QColor(fg if style else "#538afa"))
            p.drawRoundedRect(bar,3,3)
        p.setPen(QColor(fg))
        align = Qt.AlignLeft if key in ("1","lead") else Qt.AlignRight
        p.drawText(box,Qt.AlignVCenter|align,p.fontMetrics().elidedText(index.data() or "",Qt.ElideRight,box.width()))


class Frozen(TreeView):
    def paint_band_divider(self,p,height):
        p.fillRect(self.width()-2,0,2,height,QColor("#92b4e7"))

    def scrollTo(self,index,hint=QAbstractItemView.EnsureVisible):
        if index.column() in self.tree.pinned:
            super().scrollTo(index,hint)


class Grid(HaeppyTreeGrid):
    delegate_type = StyledCells
    frozenColumnsChanged = Signal(list)
    stateChanged = Signal()
    headerGroupClicked = Signal(object)
    headerGroupDoubleClicked = Signal(object)
    headerGroupContextRequested = Signal(object,object)
    pinned = ()
    updating = False
    levels = 3

    def __init__(self):
        cols = []
        for key,title,width in COLUMNS:
            numeric = key not in ("name","1","lead")
            cols.append(ColumnDef(key,title,width=width,min_width=85,
                type="number" if numeric else "text",format="#,##0" if numeric else None,
                display_formatter=(percent if key=="5" else money) if numeric else None,
                summary="count" if key=="name" else "sum" if numeric and key!="5" else None))
        super().__init__(cols,searchable=False)
        self.rules = ConditionalEngine(self._index,lambda *args:print(args))
        for c in cols:
            if c.summary=="sum":
                self.set_aggregation(c.key,"sum")
        self.set_nodes([sample()])
        self.table_view = main = self.view
        self.header = h = self._header
        main.frozen_width = 0
        self._frozen_view = fixed = Frozen(self)
        fixed.setParent(main)
        fixed.setModel(self.model)
        fixed.setSelectionModel(main.selectionModel())
        fixed.setItemDelegate(StyledCells(fixed))
        fixed.setSelectionBehavior(QAbstractItemView.SelectRows)
        fixed.setExpandsOnDoubleClick(False)
        fixed.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        fixed.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        fixed.setStyleSheet(main.styleSheet())
        self.left = left = PowerHeader(self._columns,fixed)
        fixed.setHeader(left)
        fixed.setHeaderHidden(False)
        left.set_tokens(self.tokens())
        left.setStretchLastSection(False)
        left.setFirstSectionMovable(False)
        left.setMinimumSectionSize(85)
        left.options_button.hide()
        left.sortRequested.connect(self._sort_click)
        left.contextRequested.connect(self._column_menu)
        left.sectionResized.connect(self.resize_left)
        left.sectionMoved.connect(self.move_left)
        self.divider = QFrame(main)
        self.divider.setStyleSheet("background:#92b4e7;")
        self.bands = HeaderBands(self)
        self.layout().insertWidget(1,self.bands)
        self.set_levels(3)
        for signal in (h.sectionResized,h.sectionMoved,h.geometriesChanged,h.headerHeightChanged,
                       self.filtersChanged,self.searchChanged,self.sortChanged,main.expanded,main.collapsed):
            signal.connect(self.sync)
        fixed.expanded.connect(main.expand)
        fixed.collapsed.connect(main.collapse)
        fixed.verticalScrollBar().valueChanged.connect(main.verticalScrollBar().setValue)
        main.verticalScrollBar().valueChanged.connect(fixed.verticalScrollBar().setValue)
        main.horizontalScrollBar().valueChanged.connect(self.bands.refresh)
        self.model.modelReset.connect(lambda:QTimer.singleShot(0,self.sync))
        self.set_rules(True,80,"cell",True)
        self.freeze(1)
        self.select_node("1010")

    def _consolidate(self,rows):
        super()._consolidate(rows)
        m = self.model
        for data in m.totals.values():
            data["5"] = 100*data["3"]/data["2"] if data["2"] else 0
        m.branches.set_rows(list(m.totals.values()))

    def set_rules(self,enabled,threshold,target,parents):
        red = ConditionalStyle("#b62b43","#ffe6ea",bold=True)
        amber = ConditionalStyle("#99580a","#fff2cf",bold=True)
        rules = [ConditionalRule("Umbral","5","ge",threshold,amber,target=target),
                 ConditionalRule("Exceso","5","gt",100,red,target=target,priority=5),
                 ConditionalRule("Saldo","4","lt",0,red,priority=6),
                 ConditionalRule("Proyección","gap","lt",0,red,priority=6)]
        if parents:
            rules += [replace(r,name=r.name+" (rama)",target="subtotal") for r in rules]
        self.rules.install(rules if enabled else [])
        for view in (self.view,self._frozen_view):
            view.viewport().update()

    def set_levels(self,n):
        self.levels = n
        self.bands.configure(HeaderEngine(HeaderConfig(GROUPS,levels=n,heights={1:30,2:28}),self.column_keys()))
        QTimer.singleShot(0,self.sync)

    def get_header_group(self,key):
        return self.bands.engine.groups[key]

    def frozen_count(self):
        return len(self.pinned)

    def freeze(self,col):
        h = self.header
        chosen = [] if col is None else [h.logicalIndex(i) for i in range(h.visualIndex(col)+1)
                                         if not h.isSectionHidden(h.logicalIndex(i))]
        if sum(h.sectionSize(i) for i in chosen)>max(800,self.width()-140):
            return
        self.pinned = tuple(chosen)
        h.set_frozen_header(self.left,self.pinned)
        self.view.horizontalScrollBar().setValue(0)
        self.sync()
        self.frozenColumnsChanged.emit(list(self.pinned))

    def build_column_menu(self,col):
        menu = super().build_column_menu(col)
        menu.add_freeze_actions(self.header.sectionPosition(col)+self.header.sectionSize(col)<=self.width()-140,
                                bool(self.pinned))
        menu.act_freeze.triggered.connect(lambda:self.freeze(col))
        menu.act_unfreeze.triggered.connect(lambda:self.freeze(None))
        return menu

    def _moved(self,col,old,new):
        if not self.updating and ((old<len(self.pinned)) != (new<len(self.pinned))):
            self.updating=True
            self._header.moveSection(new,old)
            self.updating=False
        super()._moved(col,old,new)

    def resize_left(self,col,old,new):
        if not self.updating and new:
            self.header.resizeSection(col,new)

    def move_left(self,col,old,new):
        if not self.updating:
            self.header.moveSection(old,new)

    def set_column_visible(self,key,visible):
        super().set_column_visible(key,visible)
        if hasattr(self,"bands"):
            if self.pinned:
                h = self.header
                self.pinned = tuple(h.logicalIndex(i) for i in range(h.visualIndex(self.pinned[-1])+1))
                h.set_frozen_header(self.left,self.pinned)
            self.sync()
            self.frozenColumnsChanged.emit(list(self.pinned))

    def _align_summary(self,*args):
        if hasattr(self,"_summary_bar") and self.summary_visible():
            self._summary_bar.relayout(self._header,self.view.viewport(),self.pinned)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        QTimer.singleShot(0,self.sync)

    def sync(self,*args):
        if self.updating or not hasattr(self,"bands"):
            return
        self.updating=True
        try:
            h, left = self.header,self.left
            main, fixed = self.view,self._frozen_view
            width = sum(h.sectionSize(c) for c in self.pinned)
            main.frozen_width = width
            fixed.setVisible(width>0)
            self.divider.setVisible(width>0)
            if width:
                left.set_filters_visible(h.filters_visible())
                left.setFixedHeight(h.header_height())
                order = self.sort_state()
                left.set_sort(self._index[order[0]] if order else -1,bool(order and order[1]=="desc"))
                for i in range(h.count()):
                    c = h.logicalIndex(i)
                    left.moveSection(left.visualIndex(c),i)
                    left.setSectionHidden(c,c not in self.pinned or h.isSectionHidden(c))
                    if c in self.pinned and not h.isSectionHidden(c):
                        left.resizeSection(c,h.sectionSize(c))
                fixed.setGeometry(0,0,width,main.viewport().geometry().bottom()+1)
                with QSignalBlocker(fixed):
                    for n in self.model.nodes.values():
                        row = self.model.rows[n]
                        parent = self.model.at(self.model.parents[n])
                        fixed.setRowHidden(row,parent,main.isRowHidden(row,parent))
                        if n.branch:
                            fixed.setExpanded(self.model.at(n),n.expanded)
                fixed.verticalScrollBar().setValue(main.verticalScrollBar().value())
                fixed.raise_()
                self.divider.setGeometry(width-2,0,2,fixed.height())
                self.divider.raise_()
            left.options_button.hide()
            h.relayout()
            self.bands.refresh()
            self._align_summary()
        finally:
            self.updating=False


class Preview(Gallery):
    def _choose_demo(self,event):
        pass

    def _show_demo(self,number):
        self.resize(1450,990)
        self.caption.setText("Prototipo visual   ·   HTG-03")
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
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,20,0,0)
        box = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        self.grid = g = Grid()
        head = QHBoxLayout()
        box.addLayout(head)
        label(head,"Presupuesto por centro de costo","font-size:19px;font-weight:600;")
        head.addStretch()
        label(head,"Encabezados",MUTED)
        self.level = combo(head,["1 nivel","2 niveles","3 niveles"],116)
        self.level.setCurrentIndex(2)
        self.level.currentIndexChanged.connect(lambda i:g.set_levels(i+1))
        self.pin = button(head,"Descongelar","Clic derecho en un título para cambiar el límite",self.toggle)
        g.frozenColumnsChanged.connect(self.pin_label)
        button(head,"Expandir todo","Expandir",g.expand_all)
        button(head,"Contraer todo","Contraer",g.collapse_all)
        row = QHBoxLayout()
        box.addLayout(row)
        row.addWidget(g.input,1)
        g.input.show()
        g.input.setPlaceholderText("Buscar centro o código…")
        self.rules = QCheckBox("Formato condicional")
        self.parents = QCheckBox("Incluir ramas")
        for cb in [self.rules,self.parents]:
            cb.setChecked(True)
            cb.setStyleSheet("color:#25446a;spacing:6px;padding:4px;")
            cb.toggled.connect(self.apply_rules)
        row.addWidget(self.rules)
        label(row,"Umbral",MUTED)
        self.limit = QSpinBox()
        self.limit.setRange(1,100)
        self.limit.setValue(80)
        self.limit.setSuffix(" %")
        self.limit.setStyleSheet("QSpinBox{border:1px solid #c5d4e9;border-radius:6px;padding:7px;color:#163560;}")
        self.limit.valueChanged.connect(self.apply_rules)
        row.addWidget(self.limit)
        self.target = combo(row,["Por celda","Por fila"],118)
        self.target.currentIndexChanged.connect(self.apply_rules)
        row.addWidget(self.parents)
        box.addWidget(g,1)
        foot = QHBoxLayout()
        box.addLayout(foot)
        self.alert = label(foot,"","color:#935509;background:#fff2cf;border-radius:5px;padding:6px 10px;")
        self.over = label(foot,"","color:#b62b43;background:#ffe6ea;border-radius:5px;padding:6px 10px;")
        foot.addStretch()
        self.note = label(foot,"",MUTED)
        g.filtersChanged.connect(self.apply_rules)
        g.searchChanged.connect(self.apply_rules)
        self.apply_rules()
        self.pin_label()
        for title,items in [
          ("Propiedades",[("Formato condicional","Ámbar desde el umbral hasta el 100 %. Rojo cuando se supera el presupuesto o el saldo es negativo. El contador considera las hojas filtradas."),
          ("Columnas congeladas","Clic derecho en un título para congelar hasta esa columna. El límite conserva espacio para las columnas desplazables."),
          ("Encabezados","El primer nivel de detalle conserva los filtros y el ordenamiento. Los dos superiores agrupan las columnas visibles.")]),
          ("Ejemplo",[("Revisar el presupuesto","Cambia el umbral a 85 % y activa Por fila. Desmarca Incluir ramas para aplicar las reglas solo a los centros."),
          ("Comparar al cierre","Desplaza la barra horizontal hasta la derecha. Compara el saldo previsto con el responsable de cada centro."),
          ("Probar filtros","Selecciona el operador menor que en Saldo y escribe 0. Revisa la ruta de Regional Sur y la consolidación.")])]:
            tab = QWidget()
            self.tabs.addTab(tab,title)
            col = QVBoxLayout(tab)
            for heading,body in items:
                label(col,heading,"font-size:18px;font-weight:600;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()

    def toggle(self):
        self.grid.freeze(None if self.grid.pinned else 1)

    def pin_label(self,*args):
        n = sum(not self.grid.header.isSectionHidden(c) for c in self.grid.pinned)
        self.pin.setText("Descongelar" if n else "Congelar dos")
        self.note.setText(("1 columna congelada" if n==1 else f"{n} columnas congeladas")+"   ·   Clic derecho en el encabezado para ajustar")

    def apply_rules(self,*args):
        g = self.grid
        threshold = self.limit.value()
        enabled = self.rules.isChecked()
        g.set_rules(enabled,threshold,"row" if self.target.currentIndex() else "cell",self.parents.isChecked())
        rates = [n.data["5"] for n in g.filtered_leaves()]
        self.alert.setText(f"{sum(threshold<=x<=100 for x in rates)} en alerta  ·  ≥ {threshold} %")
        self.over.setText(f"{sum(x>100 for x in rates)} con sobrecosto  ·  > 100 %")
        for w in (self.alert,self.over):
            w.setVisible(enabled)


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
            bar = window.grid.view.horizontalScrollBar()
            bar.setValue(bar.maximum())
            QTimer.singleShot(300,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("treegrid_format_scroll.png"))) else 1))
        QTimer.singleShot(500,capture)
    sys.exit(app.exec())
