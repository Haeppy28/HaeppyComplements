"""PG-10 and HTG-07 on the same regional budget."""
from datetime import date
from PySide6.QtWidgets import QStackedWidget, QVBoxLayout, QWidget, QHBoxLayout
from haeppycomplements.powergrid import PowerGrid, ColumnDef, SummaryCalculation
from haeppycomplements.powergrid.core.summary_types import SYMBOLS
from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeNode
from .haeppytreegrid_demo import button, combo, MUTED, money, percent

DEFAULT = SummaryCalculation("spent", "divide", "budget", "percentage")


def grids():
    cols=[ColumnDef("region","Regional",width=158),ColumnDef("lead","Responsable",width=163),
          ColumnDef("budget","Presupuesto",type="number",width=155,format="#,##0",display_formatter=money),
          ColumnDef("spent","Ejecutado",type="number",width=150,format="#,##0",display_formatter=money),
          ColumnDef("rate","Cumplimiento",type="number",width=161,format="#,##0.00",display_formatter=percent),
          ColumnDef("date","Fecha",type="date",format="dd/MM/yyyy",width=136)]
    rows=[]
    for i,(region,lead,x,y) in enumerate([
        ("Norte","Ana López",320,256),("Sur","Luis Díaz",240,252),("Centro","María Pérez",180,126),
        ("Oriente","Juan Ruiz",210,170),("Occidente","Diana Gil",150,96),("Caribe","Laura Mejía",120,90),
        ("Pacífico","Carlos Ríos",100,84),("Andina","Sara Vélez",80,56),("Eje Cafetero","Diego León",60,54),
        ("Amazonía","Sofía Castro",40,36)]):
        day=date(2025+i//6,1+(i%6)//2,5+15*(i%2))
        rows.append(dict(date=day,region=region,lead=lead,budget=x*1000,spent=y*1000,rate=y*100/x))
    a=PowerGrid(cols,rows,summary=True,zebra=False)
    groups=[TreeNode(str(k),name,[TreeNode(str(i+10),r["region"],data=r) for i,r in enumerate(rows) if i//5==k],expanded=True)
            for k,name in enumerate(["División A","División B"])]
    b=HaeppyTreeGrid(cols,nodes=groups,searchable=False)
    for key in ("budget","spent"):
        b.set_aggregation(key,"sum")
    for g in (a,b):
        g.set_summary_calculation("rate", DEFAULT)
        for key,op in [("region","count"),("budget","sum"),("spent","sum")]:
            g.set_summary(key,op)
    return a,b

class Refinements:
    def __init__(self, gallery, page, panel, label):
        self.tabs=gallery.tabs
        self.heading=gallery.heading
        self.nav_items=gallery.nav_items
        gallery.resize(1320,860)
        gallery.caption.setText("Prototipo visual   ·   Ajustes")
        self.heading.setText("Resúmenes y filtros")
        layout=QVBoxLayout(page)
        layout.setContentsMargins(0,18,0,0)
        box=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        top=QHBoxLayout()
        box.addLayout(top)
        label(top,"Presupuesto por regional","font-size:20px;font-weight:600;color:#132e51;")
        top.addStretch()
        self.mode=combo(top,["PowerGrid","HaeppyTreeGrid"],164)
        button(top,"Vaciar resúmenes","Probar de izquierda a derecha",self.empty)
        button(top,"Restablecer","Volver a la vista inicial",self.reset)
        self.stack=QStackedWidget()
        box.addWidget(self.stack,1)
        self.tables=grids()
        for g in self.tables:
            self.stack.addWidget(g)
            g.stateChanged.connect(self.report)
            g.filtersChanged.connect(self.report)
        foot=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        row=QHBoxLayout()
        foot.addLayout(row)
        self.caption2=label(row,"","font-size:16px;color:#163560;font-weight:600;")
        row.addStretch()
        button(row,"Filtrar regionales","Abrir el filtro por valores",self.values)
        button(row,"Editar cálculo","Configurar el resumen de cumplimiento",self.edit_calculation)
        self.note=label(foot,"",MUTED)
        self.mode.currentIndexChanged.connect(self.switch)
        self.report()
        for title,text in [("Propiedades","Cada celda de resumen conserva el ancho de su columna. La flecha del título abre el menú. Un embudo azul indica un filtro por valores activo, incluso con la fila de filtros oculta."),
            ("Ejemplo","Vacía los resúmenes. Pulsa bajo Presupuesto y elige Suma. Repite en Ejecutado. En Cumplimiento selecciona Resumen calculado y divide Ejecutado entre Presupuesto. Filtra por Regional para comprobar el resultado.")]:
            tab=QWidget()
            self.tabs.addTab(tab,title)
            col=QVBoxLayout(tab)
            label(col,text).setWordWrap(True)
            col.addStretch()
    def edit_calculation(self):
        g=self.current()
        g.build_summary_menu("rate").actions()[-1].trigger()

    def switch(self,i):
        self.stack.setCurrentIndex(i)
        self.heading.setText("Resúmenes y filtros")
        a,b=self.nav_items["PowerGrid"],self.nav_items["HaeppyTreeGrid"]
        styles=a.styleSheet(),b.styleSheet()
        a.setStyleSheet(styles[1])
        b.setStyleSheet(styles[0])
        self.report()
    def current(self):
        return self.tables[self.mode.currentIndex()]
    def values(self):
        g=self.current()
        g.pop=g.build_value_filter_menu(0)
        g.pop.show_for_header(g._header,0)
    def empty(self):
        g=self.current()
        for c in g._columns:
            g.set_summary(c.key,None)
    def reset(self):
        g=self.current()
        g.clear_filters()
        self.empty()
        for key,op in [("region","count"),("budget","sum"),("spent","sum")]:
            g.set_summary(key,op)
        g.set_summary_calculation("rate",DEFAULT)
    def report(self,*args):
        g=self.current()
        calc=g.summary_calculation("rate")
        if calc:
            a,b=calc.left,calc.right
            op=SYMBOLS[calc.operation]
            self.caption2.setText(f"{g.column_def(a).title}  {op}  {g.column_def(b).title}   =   {g.summary_value('rate')}")
        else:
            self.caption2.setText("Pulsa una celda de la barra para elegir su resumen")
        self.note.setText("La flecha abre el menú de la columna. El embudo azul indica un filtro por valores activo.")
