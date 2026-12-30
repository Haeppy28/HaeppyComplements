"""HTG-04 · Maqueta aislada con HaeppyTreeGrid y controles de PowerGrid."""
import sys
from pathlib import Path
from dataclasses import replace

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
import json
from gallery.components.haeppytreegrid_format_demo import BudgetGrid, button, combo, MUTED
from haeppycomplements.haeppytreegrid import SummaryScope
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPlainTextEdit)


class Preview(Gallery):
    def _choose_demo(self,event):
        pass

    def _show_demo(self,number):
        self.resize(1450,1050)
        self.caption.setText("Prototipo visual   ·   HTG-04")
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
        g = self.grid = BudgetGrid()
        g.set_header_levels(2)
        g.demo_rules(True,80,"cell",True)
        self.groups = g.model.roots[0].children
        for group in self.groups:
            group.draggable = False
        g.set_move_validator(lambda n,d,i: not n.branch and d in self.groups and
                             (d is g.get_parent(n.id) or len(g.get_parent(n.id).children)>1))
        self.history = []
        self.saved = {}
        top = QHBoxLayout()
        box.addLayout(top)
        label(top,"Centros de costo","font-size:20px;font-weight:600;color:#132e51;")
        top.addStretch()
        label(top,"Mis vistas",MUTED)
        self.names = combo(top,[],202)
        self.names.setEditable(True)
        self.names.setInsertPolicy(QComboBox.NoInsert)
        self.names.setToolTip("Escribe un nombre nuevo o selecciona una vista guardada")
        button(top,"Aplicar","Restaurar la vista seleccionada",self.apply)
        button(top,"Guardar","Guardar con el nombre escrito",self.save)
        button(top,"Restablecer","Volver a la distribución original",lambda:self.restore(self.initial))
        button(top,"Ver JSON","Inspeccionar la vista actual",self.inspect)
        row = QHBoxLayout()
        box.addLayout(row)
        row.addWidget(g.input,1)
        g.input.show()
        g.input.setPlaceholderText("Buscar centro o código…")
        button(row,"Expandir todo","Mostrar todos los centros",g.expand_all)
        button(row,"Contraer todo","Cerrar ramas",g.collapse_all)
        self.resume = button(row,"Quitar filtros y orden","Reactivar movimientos",self.clear)
        box.addWidget(g,1)
        foot = panel(layout,style="background:white;border:1px solid #d5dfec;border-radius:9px;")
        actions = QHBoxLayout()
        foot.addLayout(actions)
        self.selected = label(actions,"","font-weight:600;color:#163560;font-size:16px;")
        actions.addStretch()
        label(actions,"Mover a",MUTED)
        self.dest = combo(actions,[n.text for n in self.groups],190)
        self.dest.setCurrentIndex(1)
        self.move = button(actions,"Mover","Colocar al final de la rama",self.transfer)
        self.undo = button(actions,"Deshacer","Revertir el último traslado",self.revert)
        self.status = label(foot,"",MUTED)
        self.json = QPlainTextEdit()
        self.json.setReadOnly(True)
        self.json.setStyleSheet("background:white;color:#193453;font:14px Consolas;padding:12px;")
        for title,lines in [
            ("Propiedades",[("Vistas de usuario","Selecciona una vista y pulsa Aplicar. Para guardar otra, escribe un nombre en Mis vistas y pulsa Guardar. Un nombre existente actualiza esa vista en memoria."),
             ("Persistencia","Ver JSON muestra el estado actual. Esta muestra conserva las vistas solo durante la sesión. Aplicar una vista no mueve centros ni modifica sus valores."),
             ("Movimiento","Arrastra un centro desde la primera columna. Suelta sobre una rama o entre dos centros. La demo protege la raíz, las áreas y el último centro de cada área.")]),
            ("Ejemplo",[("Comparar vistas","Aplica Sobrecostos y revisa el saldo negativo. Vuelve a Presupuesto general para ver todas las áreas."),
             ("Trasladar un centro","Selecciona Regional Norte, elige Operaciones y pulsa Mover. Comprueba los subtotales. Aplica otra vista y vuelve a la original. Deshacer revierte el traslado.")])]:
            tab = QWidget()
            self.tabs.addTab(tab,title)
            col = QVBoxLayout(tab)
            for name,body in lines:
                label(col,name,"font-size:18px;font-weight:600;")
                label(col,body).setWordWrap(True)
                col.addSpacing(18)
            col.addStretch()
        self.tabs.addTab(self.json,"JSON de la vista")
        self.tabs.currentChanged.connect(lambda i:self.inspect() if i==3 else None)
        self.initial = self.snapshot()
        self.saved["Presupuesto general"] = self.initial
        other = json.loads(self.initial)
        other["filters"] = {"4":["lt","0"]}
        other["selected"] = "1020"
        other["hidden"] = ["forecast","gap"]
        other["levels"] = 1
        self.saved["Sobrecostos"] = json.dumps(other)
        self.names.addItems(list(self.saved))
        for signal in (g.selectionChanged,g.filtersChanged,g.searchChanged,g.sortChanged):
            signal.connect(self.update_actions)
        g.nodeMoved.connect(self.moved)
        g.moveRejected.connect(lambda *a:self.status.setText(a[-1]))
        self.update_actions()

    def snapshot(self):
        g = self.grid
        if g._pending:
            g._apply_pending()
        keys = g.visual_order()
        state = dict(version=1,columns=keys,hidden=[k for k in keys if not g.column_visible(k)],
            widths={k:g.column_width(k) for k in keys if g.column_visible(k)},
            frozen=g.frozen_count(),levels=g.header_levels(),sort=g.sort_state(),
            filters={k:g.filter_of(k) for k in keys if g.filter_of(k)[1]},
            values={k:sorted(v) for k in keys if (v:=g.model.proxy.get_value_filter(g._index[k])) is not None},
            search=g.input.text(),filters_visible=g.filters_visible(),summary=g.summary_visible(),
            scope=g.summary_scope().value,operations={k:g.summary_op(k) for k in keys},
            expanded=[n.id for n in g.model.nodes.values() if n.expanded],
            selected=g.get_selected_node().id if g.get_selected_node() else None)
        return json.dumps(state,indent=2,ensure_ascii=False)

    def inspect(self):
        self.json.setPlainText(self.snapshot())
        self.tabs.setCurrentWidget(self.json)

    def save(self):
        key = self.names.currentText().strip()
        if not key:
            self.status.setText("Escribe un nombre para la vista.")
            return
        self.saved[key] = self.snapshot()
        if self.names.findText(key)<0:
            self.names.addItem(key)
        self.names.setCurrentText(key)
        self.status.setText(f"Vista «{key}» guardada en memoria durante esta sesión.")

    def apply(self):
        data = self.saved.get(self.names.currentText().strip())
        if data:
            self.restore(data)
        else:
            self.status.setText("Selecciona una vista guardada.")

    def restore(self,data):
        s = json.loads(data)
        g = self.grid
        self.clear()
        g.unfreeze_columns()
        g.reset_columns()
        for i,k in enumerate(s["columns"]):
            g.move_column(k,i)
            if k in s["widths"]:
                g.set_column_width(k,s["widths"][k])
            g.set_column_visible(k,k not in s["hidden"])
            if g.summary_op(k)!=s["operations"][k]:
                g.set_summary(k,s["operations"][k])
        g.set_summary_scope(SummaryScope(s["scope"]))
        g.set_summary_visible(s["summary"])
        g.set_filters_visible(s["filters_visible"])
        g.set_header_levels(s["levels"])
        g.set_frozen_count(s["frozen"])
        if s["sort"]:
            g.sort_by(*s["sort"])
        for k,v in s["filters"].items():
            g.set_filter(k,*v)
        for k,v in s["values"].items():
            g.model.proxy.set_value_filter(g._index[k],v)
        g._refresh()
        g.search(s["search"])
        g.view.setCurrentIndex(g.model.at(g.get_node(s["selected"])))
        g._expand_ids(s["expanded"])
        self.update_actions()

    def clear(self):
        self.grid.clear_filters()
        self.grid.sort_by("name",None)

    def update_actions(self,*args):
        g = self.grid
        n = g.get_selected_node()
        active = not (g.query or g.has_filters() or g.sort_state())
        g.set_drag_drop(active)
        g._frozen_view.setDragEnabled(active)
        self.resume.setEnabled(not active)
        self.selected.setText(n.text+"   ·   "+g.get_parent(n.id).text if n and not n.branch else "Selecciona un centro")
        self.move.setEnabled(bool(active and n and not n.branch))
        self.dest.setEnabled(self.move.isEnabled())
        self.undo.setEnabled(active and bool(self.history))
        self.status.setText("Arrastra un centro para cambiar su posición o elige la rama de destino." if active
                            else "Movimientos en pausa. Quita la búsqueda, los filtros y el orden para continuar.")

    def transfer(self):
        g = self.grid
        n = g.get_selected_node()
        dest = self.groups[self.dest.currentIndex()]
        if not g.move_node(n.id,dest.id) and dest.children[-1] is n:
            self.status.setText("El centro ya está en esa posición.")

    def moved(self,n,old,i,dest,j):
        if not getattr(self,"reverting",False):
            self.history.append((n.id,old.id,i))
        self.grid.expand_node(dest.id)
        self.update_actions()
        self.status.setText(f"{n.text}   ·   {old.text} → {dest.text}   ·   Posición {j+1}   ·   Subtotales actualizados")

    def revert(self):
        self.reverting = True
        try:
            if self.grid.move_node(*self.history[-1]):
                self.history.pop()
                self.update_actions()
                self.status.setText("Último movimiento deshecho.")
        finally:
            self.reverting = False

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
            window.transfer()
            QTimer.singleShot(300,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("treegrid_views_moved.png"))) else 1))
        QTimer.singleShot(500,capture)
    sys.exit(app.exec())
