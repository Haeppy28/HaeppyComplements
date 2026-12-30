from dataclasses import replace
from haeppycomplements.haeppytreegrid import TreeLazyConfig, TreeCacheConfig, TreeLoadResult, TreeLoadState
from PySide6.QtCore import Qt, QTimer, QModelIndex
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QCheckBox
from .haeppytreegrid_demo import button, combo, MUTED, money, cost_icon
from haeppycomplements.haeppytreegrid import (TreeNode, HaeppyTreeGrid, ColumnDef,
    ConditionalRule, ConditionalStyle, HeaderConfig, HeaderGroup)
from haeppycomplements.haeppytreegrid.model import GridModel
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
        super().__init__(cols,searchable=False,header_config=HeaderConfig(groups),frozen_count=2,
            lazy_config=TreeLazyConfig(enabled=True,block_size=5))
        for k in ("budget","spent","balance"):
            self.set_aggregation(k,"sum")
        self.set_rules([ConditionalRule("Saldo negativo","balance","lt",0,
                        ConditionalStyle("#b62b43","#ffe6ea",bold=True))])
        self.areas=[TreeNode(str(10*i),name,droppable=True,data={"code":str(10*i)})
                    for i,name in enumerate(AREAS,1)]
        self.set_nodes(self.areas)
        self.focus=self.areas[0]
        self.loadRequested.connect(self.fetch)
        self.loadStarted.connect(self.started)
        self.loadFinished.connect(self.finished)
        self.loadFailed.connect(self.failed)
        self.loadCancelled.connect(self.cancelled)
        self.nodeExpanded.connect(self.selected)
        self.selectionChanged.connect(self.selected)
        self.reloadRequested.connect(self.reload_area)
        self.load_children(self.focus.id)

    def status(self,n):
        info=self.branch_info(n.id)
        if info.state==TreeLoadState.LOADING:
            return "Cargando…"
        if info.state==TreeLoadState.ERROR:
            return "Error de carga"
        if not n.children:
            return "Sin cargar"
        return f"{number(len(n.children))} de {number(TOTAL)}"

    def update_status(self):
        self.refresh_rules()
        if hasattr(self,"report"):
            self.report()

    def selected(self,n):
        if n:
            self.focus=n if n.branch else self.get_parent(n.id)
            self.update_status()

    def started(self,r):
        self.focus=self.get_node(r.parent_id)
        self.message=f"Solicitando {r.limit} centros de {self.focus.text}…"
        self.update_status()

    def fetch(self,r):
        if r.purpose=="export":
            self.export_block(r)
            return
        self.requests+=1
        fail=self.fail_next
        self.fail_next=False
        self.update_status()
        def deliver():
            if self.request_cancelled(r.request_id):
                return
            if fail:
                self.provide_error(r.request_id,"Error de carga")
                return
            nodes=[TreeNode(code,title,data=values) for code,title,values in batch(r.parent_id,r.offset,r.limit)]
            self.provide_data(r.request_id,TreeLoadResult(nodes,total=TOTAL))
        if self.requests==1:
            deliver()
        else:
            QTimer.singleShot(1400,self,deliver)

    def export_block(self,r):
        # The simulated source indexes just one area at a time.
        from haeppycomplements.powergrid.core.model import TableModel
        from haeppycomplements.powergrid.core.proxy import FilterProxyModel
        from haeppycomplements.haeppytree.search import fold
        key=(r.parent_id,r.search,repr(r.filters),r.sort)
        indices=None
        if r.search or r.filters or r.sort:
            if getattr(self,"_export_key",None)!=key or not r.offset:
                values=[dict(data,name=title) for _,title,data in batch(r.parent_id,0,TOTAL)]
                table=TableModel(self._columns)
                table.set_rows(values)
                proxy=FilterProxyModel()
                proxy.setSourceModel(table)
                for k,f in r.filters.items():
                    col=self._index[k]
                    if f["text"]:
                        proxy.set_text_filter(col,f["operator"],f["text"])
                    if f["values"] is not None:
                        proxy.set_value_filter(col,set(f["values"]))
                self._indices=[i for i in proxy.source_rows() if not r.search or
                               fold(r.search) in fold(values[i]["name"]+" "+values[i]["code"])]
                if r.sort:
                    self._indices.sort(key=lambda i:values[i][r.sort[0]],reverse=r.sort[1]=="desc")
                self._export_key=key
            indices=self._indices
        total=TOTAL if indices is None else len(indices)
        rows=batch(r.parent_id,r.offset,r.limit) if indices is None else (
            next(batch(r.parent_id,i,1)) for i in indices[r.offset:r.offset+r.limit])
        self.provide_data(r.request_id,TreeLoadResult(
            [TreeNode(code,title,data=data) for code,title,data in rows],total=total))

    def finished(self,r,result):
        n=self.get_node(r.parent_id)
        for child in result.nodes:
            child.icon=self.icon
        if self.focus is n:
            self.select_node(n.id)
        self.message=f"{n.text}   ·   {len(result.nodes)} centros recibidos del proveedor simulado"
        self.update_status()

    def failed(self,r,error):
        self.focus=self.get_node(r.parent_id)
        self.message=error
        self.update_status()

    def cancelled(self,r):
        self.message=f"Solicitud cancelada para {self.get_node(r.parent_id).text}."
        self.update_status()

    def release(self):
        n=self.focus
        self.select_node(n.id)
        if self.release_branch(n.id):
            self.message=f"{n.text} liberada. Expande la rama para cargarla de nuevo."
            self.update_status()

    def reload_area(self):
        self.reload_branch(self.focus.id)


class LazyDemo:
    def __init__(self,tabs,page,panel,label):
        self.tabs=tabs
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
        self.size_box.currentIndexChanged.connect(lambda i:g.set_lazy_config(replace(g.get_lazy_config(),block_size=(5,25,100)[i])))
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
        cfg=self.grid.get_lazy_config()
        self.grid.set_lazy_config(replace(cfg,cache=TreeCacheConfig(enabled=enabled,max_blocks=8)))
        self.report()

    def load(self):
        g=self.grid
        key=g.focus.id
        if g.is_loading(key):
            g.cancel_load(key)
        elif g.branch_info(key).state==TreeLoadState.ERROR:
            g.retry_load(key)
        else:
            g.load_more(key)

    def report(self,*args):
        g=self.grid
        n=g.focus
        loading=g.is_loading(n.id)
        failed=g.branch_info(n.id).state==TreeLoadState.ERROR
        if not g.fail_next:
            self.fail_box.setChecked(False)
        self.area.setText(f"{n.text}   ·   {number(len(n.children))} de 20.000")
        self.more.setText("Cancelar" if loading else "Reintentar" if failed else "Cargar más" if n.children else "Cargar")
        self.more.setEnabled(loading or (not g.has_filters() and (failed or len(n.children)<TOTAL)))
        self.reload_btn.setEnabled(not loading and not g.has_filters())
        self.release_btn.setEnabled(not loading and bool(n.children) and not g.has_filters())
        self.note.setStyleSheet("color:#b62b43;font-size:14px;" if failed else MUTED)
        self.note.setText("Quita los filtros para solicitar más centros." if g.has_filters() else f"No se pudo cargar {n.text}. Los datos anteriores se conservan." if failed else g.message)
        self.stats.setText(f"{number(len(g.model.records))} cargados   ·   {g.requests} {'consulta' if g.requests==1 else 'consultas'}   ·   {g.cache_info()["hits"]} {'acierto' if g.cache_info()["hits"]==1 else 'aciertos'}")
