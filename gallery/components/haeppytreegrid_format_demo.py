from dataclasses import replace
from .haeppytreegrid_demo import dataset, money, percent, button, combo, MUTED
from haeppycomplements.haeppytreegrid import (HaeppyTreeGrid, ColumnDef, ProgressStyle,
    ConditionalRule, ConditionalStyle, HeaderGroup, HeaderConfig)
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QVBoxLayout, QWidget, QSpinBox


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


class BudgetGrid(HaeppyTreeGrid):
    def __init__(self):
        cols = []
        for key,title,width in COLUMNS:
            numeric = key not in ("name","1","lead")
            cols.append(ColumnDef(key,title,width=width,min_width=85,
                type="number" if numeric else "text",format="#,##0" if numeric else None,
                display_formatter=(percent if key=="5" else money) if numeric else None,
                summary="count" if key=="name" else "sum" if numeric and key!="5" else None))
        super().__init__(cols,searchable=False, frozen_count=2,
                         header_config=HeaderConfig(GROUPS,levels=3,heights={1:30,2:28}))
        self.set_progress_style("5",ProgressStyle(color="#538afa"))
        for c in cols:
            if c.summary=="sum":
                self.set_aggregation(c.key,"sum")
        self.set_nodes([sample()])
        self.select_node("1010")

    def _consolidate(self,rows):
        super()._consolidate(rows)
        m = self.model
        for data in m.totals.values():
            data["5"] = 100*data["3"]/data["2"] if data["2"] else 0
        m.branches.set_rows(list(m.totals.values()))

    def demo_rules(self,enabled,threshold,target,parents):
        red = ConditionalStyle("#b62b43","#ffe6ea",bold=True)
        amber = ConditionalStyle("#99580a","#fff2cf",bold=True)
        rules = [ConditionalRule("Umbral","5","ge",threshold,amber,target=target),
                 ConditionalRule("Exceso","5","gt",100,red,target=target,priority=5),
                 ConditionalRule("Saldo","4","lt",0,red,priority=6),
                 ConditionalRule("Proyección","gap","lt",0,red,priority=6)]
        if parents:
            rules += [replace(r,name=r.name+" (rama)",target="subtotal") for r in rules]
        code = ConditionalRule("Código", "1", "not_empty", None, ConditionalStyle("#57708d"))
        base = [code, replace(code, name="Código de rama", target="subtotal")]
        self.set_rules(base + rules if enabled else base)


class FormatDemo:
    def __init__(self,tabs,page,panel,label):
        self.tabs = tabs
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0,20,0,0)
        box = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        self.grid = g = BudgetGrid()
        head = QHBoxLayout()
        box.addLayout(head)
        label(head,"Presupuesto por centro de costo","font-size:19px;font-weight:600;")
        head.addStretch()
        label(head,"Encabezados",MUTED)
        self.level = combo(head,["1 nivel","2 niveles","3 niveles"],116)
        self.level.setCurrentIndex(2)
        self.level.currentIndexChanged.connect(lambda i:g.set_header_levels(i+1))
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
        self.grid.set_frozen_count(0 if self.grid.frozen_count() else 2)

    def pin_label(self,*args):
        n = self.grid.frozen_count()
        self.pin.setText("Descongelar" if n else "Congelar dos")
        self.note.setText(("1 columna congelada" if n==1 else f"{n} columnas congeladas")+"   ·   Clic derecho en el encabezado para ajustar")

    def apply_rules(self,*args):
        g = self.grid
        threshold = self.limit.value()
        enabled = self.rules.isChecked()
        g.demo_rules(enabled,threshold,"row" if self.target.currentIndex() else "cell",self.parents.isChecked())
        rates = [n.data["5"] for n in g.filtered_leaves()]
        self.alert.setText(f"{sum(threshold<=x<=100 for x in rates)} en alerta  ·  ≥ {threshold} %")
        self.over.setText(f"{sum(x>100 for x in rates)} con sobrecosto  ·  > 100 %")
        for w in (self.alert,self.over):
            w.setVisible(enabled)
