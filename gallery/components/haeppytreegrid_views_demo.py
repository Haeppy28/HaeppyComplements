import json
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPlainTextEdit
from .haeppytreegrid_format_demo import BudgetGrid, button, combo, MUTED


class ViewsDemo:
    def __init__(self, tabs, page, panel, label):
        self.tabs = tabs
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
        g.set_drag_drop(True)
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
        g.movementAvailabilityChanged.connect(self.update_actions)
        g.nodeMoved.connect(self.moved)
        g.moveRejected.connect(lambda *a:self.status.setText(a[-1]))
        self.update_actions()

    def snapshot(self):
        return json.dumps(self.grid.save_state(),indent=2,ensure_ascii=False)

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
        self.grid.restore_state(json.loads(data))
        self.update_actions()

    def clear(self):
        self.grid.clear_filters()
        self.grid.sort_by("name",None)

    def update_actions(self,*args):
        g = self.grid
        n = g.get_selected_node()
        active = g.movement_available()
        self.resume.setEnabled(not active)
        self.selected.setText(n.text+"   ·   "+g.get_parent(n.id).text if n and not n.branch else "Selecciona un centro")
        self.move.setEnabled(bool(active and n and not n.branch))
        self.dest.setEnabled(self.move.isEnabled())
        self.undo.setEnabled(active and g.has_moves())
        self.status.setText("Arrastra un centro para cambiar su posición o elige la rama de destino." if active
                            else "Movimientos en pausa. Quita la búsqueda, los filtros y el orden para continuar.")

    def transfer(self):
        g = self.grid
        n = g.get_selected_node()
        dest = self.groups[self.dest.currentIndex()]
        if not g.move_node(n.id,dest.id) and dest.children[-1] is n:
            self.status.setText("El centro ya está en esa posición.")

    def moved(self,n,old,i,dest,j):
        self.grid.expand_node(dest.id)
        self.update_actions()
        self.status.setText(f"{n.text}   ·   {old.text} → {dest.text}   ·   Posición {j+1}   ·   Subtotales actualizados")

    def revert(self):
        if self.grid.undo_move():
            self.update_actions()
            self.status.setText("Último movimiento deshecho.")
