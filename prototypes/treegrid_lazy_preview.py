"""HTG-06 · Maqueta aislada con HaeppyTreeGrid y controles de PowerGrid."""
import sys
from pathlib import Path
from dataclasses import replace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
from PySide6.QtCore import Qt, QTimer, QModelIndex
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QCheckBox
from gallery.components.haeppytreegrid_demo import button, combo, MUTED, money, cost_icon
from haeppycomplements.haeppytreegrid import (TreeNode, HaeppyTreeGrid, ColumnDef,
    ConditionalRule, ConditionalStyle, HeaderConfig, HeaderGroup)
from haeppycomplements.haeppytreegrid.model import GridModel
from haeppycomplements.powergrid.core.paging_cache import PageCache
from haeppycomplements.powergrid.core.paging_types import PageCacheConfig

AREAS = ["Dirección comercial","Operaciones","Administración","Tecnología","Talento humano"]
TOTAL = 20000


def number(n):
    return f"{n:,}".replace(",", ".")


def batch(key, start, limit):
    names = ["Regional Norte","Regional Sur","Regional Centro","Regional Oriente","Regional Occidente"]
    people = ["Ana López","Luis Díaz","María Pérez","Juan Ruiz","Diana Gil"]
    for i in range(start,min(start+limit,TOTAL)):
        code = f"{key}-{i+1:05}"
        title = names[i] if i<5 and key=="10" else f"Centro {code}"
        budget = (320,240,180,210,150)[i%5]*1000000 + (i//5)*1000
        spent = budget*(80,105,70,95,64)[i%5]//100
        yield code,title,dict(code=code,owner=people[i%5],budget=budget,spent=spent,balance=budget-spent)


class LazyModel(GridModel):
    def hasChildren(self,parent=QModelIndex()):
        if parent.isValid() and parent.column()==0 and parent.internalPointer().branch:
            return True
        return super().hasChildren(parent)

    def data(self,index,role=Qt.DisplayRole):
        if index.isValid() and role==Qt.DisplayRole:
            n=index.internalPointer()
            if n.branch:
                key=self.owner._columns[index.column()].key
                if key=="owner":
                    return self.owner.status(n)
                if not n.children and key in ("budget","spent","balance"):
                    return ""
        return super().data(index,role)


class LazyGrid(HaeppyTreeGrid):
    model_type=LazyModel

    def __init__(self):
        self.pending={}
        self.failures={}
        self.cache=PageCache(PageCacheConfig(enabled=False,max_pages=8))
        self.requests=0
        self.busy=False
        self.focus=None
        self.limit=5
        self.fail_next=False
        self.message="Expande una rama para solicitar sus centros."
        self.icon=cost_icon()
        cols=[ColumnDef("name","Centro de costo",width=252,summary="count"),
              ColumnDef("code","Código",width=116),ColumnDef("owner","Responsable",width=187)]
        for k,title in [("budget","Presupuesto"),("spent","Ejecutado"),("balance","Saldo")]:
            cols.append(ColumnDef(k,title,type="number",width=186,format="#,##0",display_formatter=money,summary="sum"))
        groups=[HeaderGroup("area","Organización",["name","code"]),
                HeaderGroup("loading","Carga por rama",["owner"]),
                HeaderGroup("amounts","Importes cargados en COP",["budget","spent","balance"])]
        super().__init__(cols,searchable=False,header_config=HeaderConfig(groups),frozen_count=2)
        for k in ("budget","spent","balance"):
            self.set_aggregation(k,"sum")
        self.set_rules([ConditionalRule("Saldo negativo","balance","lt",0,
                        ConditionalStyle("#b62b43","#ffe6ea",bold=True))])
        self.areas=[TreeNode(str(10*i),name,droppable=True,data={"code":str(10*i)})
                    for i,name in enumerate(AREAS,1)]
        self.set_nodes(self.areas)
        self.focus=self.areas[0]
        self.nodeExpanded.connect(self.expanded_area)
        self.nodeCollapsed.connect(self.collapsed_area)
        self.selectionChanged.connect(self.selected)
        self.reloadRequested.connect(self.reload_area)
        self.request(self.focus,immediate=True)

    def status(self,node):
        if node.id in self.pending:
            return "Cargando…"
        if node.id in self.failures:
            return "Error de carga"
        if not node.children:
            return "Sin cargar"
        return f"{number(len(node.children))} de {number(TOTAL)}"

    def repaint_status(self):
        self.refresh_rules()
        if hasattr(self,"report"):
            self.report()

    def selected(self,n):
        if not self.busy and n:
            self.focus=n if n.branch else self.get_parent(n.id)
            self.repaint_status()

    def expanded_area(self,n):
        if self.busy or self.has_filters():
            return
        self.focus=n
        if not n.children and n.id not in self.failures:
            self.request(n)
        self.repaint_status()

    def collapsed_area(self,n):
        if not self.busy and n.id in self.pending:
            self.cancel(n)

    def cancel(self,n):
        timer=self.pending.pop(n.id,None)
        if timer:
            timer.stop()
            timer.deleteLater()
            self.message=f"Solicitud cancelada para {n.text}."
        self.repaint_status()

    def request(self,n,immediate=False,replace=False,limit=None):
        if n.id in self.pending or self.has_filters():
            return
        start=0 if replace else len(n.children)
        if start>=TOTAL:
            return
        self.focus=n
        self.failures.pop(n.id,None)
        key=(n.id,start,limit or self.limit)
        cached=None if replace or self.fail_next else self.cache.get(key)
        fail=self.fail_next
        self.fail_next=False
        if cached is None:
            self.requests+=1
        timer=QTimer(self)
        timer.setSingleShot(True)
        self.pending[n.id]=timer
        self.message=f"Solicitando {key[2]} centros de {n.text}…"
        self.repaint_status()

        def finish():
            if self.pending.get(n.id) is not timer:
                return
            del self.pending[n.id]
            timer.deleteLater()
            if fail:
                self.failures[n.id]=(replace,key[2])
                self.focus=n
                self.message=f"No se pudo cargar {n.text}. Los datos anteriores se conservan."
                self.repaint_status()
                return
            data=cached if cached is not None else list(batch(*key))
            if cached is None:
                self.cache.put(key,data)
            children=[TreeNode(code,title,data=values,icon=self.icon) for code,title,values in data]
            self.busy=True
            try:
                if replace:
                    n.children.clear()
                n.children.extend(children)
                n.expanded=True
                self._reload()
                if n is self.focus:
                    self.select_node(n.id)
            finally:
                self.busy=False
            source="caché" if cached is not None else "proveedor simulado"
            self.message=f"{n.text}   ·   {len(data)} centros recibidos del {source}" if cached is None else f"{n.text}   ·   {len(data)} centros recuperados de la caché"
            self.repaint_status()
        if immediate:
            finish()
        else:
            timer.timeout.connect(finish)
            timer.start(80 if cached is not None else 1400)

    def release(self):
        n=self.focus
        self.cancel(n)
        self.failures.pop(n.id,None)
        self.busy=True
        self.select_node(n.id)
        n.children.clear()
        n.expanded=False
        self._reload()
        self.busy=False
        self.message=f"{n.text} liberada. Expande la rama para cargarla de nuevo."
        self.repaint_status()

    def reload_area(self):
        self.request(self.focus,replace=True)


class Preview(Gallery):
    def _choose_demo(self,event):
        pass

    def _show_demo(self,number):
        self.resize(1450,990)
        self.caption.setText("Prototipo visual   ·   HTG-06")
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
        self.grid=g=LazyGrid()
        head=QHBoxLayout()
        box.addLayout(head)
        label(head,"Centros de costo","font-size:20px;font-weight:600;color:#132e51;")
        label(head,"100.000 disponibles","background:#e9f2ff;color:#2055ac;padding:5px 9px;border-radius:5px;font-size:13px;")
        head.addStretch()
        label(head,"Bloque",MUTED)
        self.size_box=combo(head,["5 centros","25 centros","100 centros"],125)
        self.size_box.currentIndexChanged.connect(lambda i:setattr(g,"limit",(5,25,100)[i]))
        self.cache_box=QCheckBox("Caché")
        self.cache_box.setStyleSheet("color:#25446a;spacing:6px;padding:4px;")
        self.cache_box.toggled.connect(self.cache_changed)
        head.addWidget(self.cache_box)
        self.fail_box=QCheckBox("Simular error")
        self.fail_box.setStyleSheet(self.cache_box.styleSheet())
        head.addWidget(self.fail_box)
        self.fail_box.toggled.connect(lambda enabled:setattr(g,"fail_next",enabled))
        row=QHBoxLayout()
        box.addLayout(row)
        row.addWidget(g.input,1)
        g.input.show()
        g.input.setPlaceholderText("Buscar en los centros cargados…")
        button(row,"Limpiar filtros","Quitar filtros y búsqueda",g.clear_filters)
        button(row,"Contraer todo","Cerrar ramas",g.collapse_all)
        box.addWidget(g,1)
        foot=panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        actions=QHBoxLayout()
        foot.addLayout(actions)
        self.area=label(actions,"","font-size:16px;font-weight:600;color:#163560;")
        actions.addStretch()
        self.more=button(actions,"Cargar más","Traer el siguiente bloque",self.load)
        self.reload_btn=button(actions,"Recargar","Reemplazar por el primer bloque del proveedor",g.reload_area)
        self.release_btn=button(actions,"Liberar rama","Retirar los centros de la tabla",g.release)
        stats=QHBoxLayout()
        foot.addLayout(stats)
        self.note=label(stats,"",MUTED)
        stats.addStretch()
        self.stats=label(stats,"",MUTED)
        g.report=self.report
        g.filtersChanged.connect(self.report)
        g.searchChanged.connect(self.report)
        self.report()
        for title,entries in [
            ("Propiedades",[("Carga por rama","Cada área dispone de 20.000 centros. La demo genera únicamente el bloque solicitado y simula una espera de 1,4 segundos sin conexión externa."),
            ("Resumen parcial","El resumen y los subtotales consideran los centros cargados. Total filtrado aplica los filtros locales. Total general incluye también los registros cargados que el filtro oculta."),
            ("Caché opcional","Conserva hasta ocho bloques por orden de uso. Liberar rama retira los centros de la tabla. Recargar vuelve a consultar el primer bloque y sustituye el contenido de esa rama.")]),
            ("Ejemplo",[("Carga simultánea","Abre Operaciones y Tecnología. Selecciona una rama y pulsa Cargar más. Cancela mientras se reciben los datos."),
            ("Recuperar un bloque","Activa Caché y abre una rama sin cargar. Libérala y ábrela de nuevo con el mismo tamaño de bloque. Observa las consultas y los aciertos."),
            ("Reintentar","Activa Simular error y pulsa Cargar más. Los centros anteriores se conservan. Pulsa Reintentar para recuperar el bloque.")])]:
            tab=QWidget()
            self.tabs.addTab(tab,title)
            col=QVBoxLayout(tab)
            for title,body in entries:
                label(col,title,"font-size:18px;font-weight:600;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()

    def cache_changed(self,enabled):
        self.grid.cache=PageCache(PageCacheConfig(enabled=enabled,max_pages=8))
        self.report()

    def load(self):
        g=self.grid
        n=g.focus
        if n.id in g.pending:
            g.cancel(n)
        elif n.id in g.failures:
            replace,limit=g.failures[n.id]
            g.request(n,replace=replace,limit=limit)
        else:
            g.request(n)

    def report(self,*args):
        g=self.grid
        n=g.focus
        loading=n.id in g.pending
        failed=n.id in g.failures
        if not g.fail_next:
            self.fail_box.setChecked(False)
        self.area.setText(f"{n.text}   ·   {number(len(n.children))} de 20.000")
        self.more.setText("Cancelar" if loading else "Reintentar" if failed else "Cargar más" if n.children else "Cargar")
        self.more.setEnabled(loading or (not g.has_filters() and (failed or len(n.children)<TOTAL)))
        self.reload_btn.setEnabled(not loading and not g.has_filters())
        self.release_btn.setEnabled(not loading and bool(n.children) and not g.has_filters())
        self.note.setStyleSheet("color:#b62b43;font-size:14px;" if failed else MUTED)
        self.note.setText("Quita los filtros para solicitar más centros." if g.has_filters() else f"No se pudo cargar {n.text}. Los datos anteriores se conservan." if failed else g.message)
        self.stats.setText(f"{number(len(g.model.records))} cargados   ·   {g.requests} {'consulta' if g.requests==1 else 'consultas'}   ·   {g.cache.hits} {'acierto' if g.cache.hits==1 else 'aciertos'}")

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
            window.fail_box.setChecked(True)
            window.load()
            QTimer.singleShot(1750,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("treegrid_lazy_error.png"))) else 1))
        QTimer.singleShot(500,capture)
    sys.exit(app.exec())
