"""HTG-02 · Prototipo PySide6 aislado. Trabaja solo en memoria."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, panel, label
from gallery.components.haeppytreegrid_demo import (
    ExampleGrid, ExampleModel, Cells, dataset, money, percent, BASE, button, combo, MUTED,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import QApplication, QCheckBox, QWidget, QVBoxLayout, QHBoxLayout


def two_largest(leaves):
    return sum(sorted((n.data["4"] for n in leaves), reverse=True)[:2])


class Model(ExampleModel):
    def flags(self, index):
        flags = super().flags(index)
        if not self.owner.editing:
            flags &= ~Qt.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.EditRole):
        if not index.isValid() or role != Qt.EditRole or not self.flags(index) & Qt.ItemIsEditable:
            return False
        if not 0 <= value <= 100:
            return False
        return super().setData(index, value, role)


class Editor(Cells):
    def paint_value(self, painter, rect, index):
        grid = self.parent().tree
        node = index.internalPointer()
        if grid.marks and index.column() == 3 and grid.modified(node):
            painter.fillRect(rect.adjusted(0, 1, 0, -1), QColor("#fff3d8"))
            painter.fillRect(rect.left(), rect.top()+2, 3, rect.height()-4, QColor("#ed9a20"))
        super().paint_value(painter, rect, index)


class EditGrid(ExampleGrid):
    model_type = Model
    delegate_type = Editor
    editing = marks = True
    aggregate = None

    def modified(self, node):
        return not node.branch and self.original.get(node.id) != node.data["3"]

    def _consolidate(self, rows):
        super()._consolidate(rows)
        if self.aggregate:
            groups = {node: [] for node in self.model.branch_rows}
            for i in rows:
                leaf = self.model.records[i]
                for parent in self.get_path(leaf.id)[:-1]:
                    groups[parent].append(leaf)
            for node, leaves in groups.items():
                self.model.totals[node]["4"] = self.aggregate(leaves)
            self.model.branches.set_rows(list(self.model.totals.values()))


class Preview(Gallery):
    def _choose_demo(self, event):
        pass

    def _show_demo(self, number):
        self.resize(1420, 940)
        self.caption.setText("Prototipo visual   ·   HTG-02")
        self.heading.setText("HaeppyTreeGrid")
        a,b = self.nav_items["PowerGrid"],self.nav_items["HaeppyTreeGrid"]
        active = a.styleSheet()
        a.setStyleSheet(b.styleSheet())
        b.setStyleSheet(active)
        for name in ("PowerGrid","HaeppyTree"):
            item = self.nav_items[name]
            item.setToolTip("")
            item.unsetCursor()
            item.mousePressEvent = lambda e: None
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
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
        g = self.grid = EditGrid(True)
        # Conservar las reglas de las filas y heredar ambas barras de PowerGrid.
        g.view.setStyleSheet(g.view.styleSheet().partition("QScrollBar:")[0])
        g.original = {}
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
        g.selectionChanged.connect(self.update_status)
        g.reloadRequested.connect(self.reset)
        self.calc.currentIndexChanged.connect(self.set_formula)
        self.editable.toggled.connect(self.options)
        self.marked.toggled.connect(self.options)
        self.reset()
        self.change("1010",22)
        self.change("1020",13)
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
        g = self.grid
        g.editing = self.editable.isChecked()
        g.marks = self.marked.isChecked()
        g.view.viewport().update()

    def set_formula(self,index):
        self.grid.aggregate = two_largest if index else None
        self.grid._refresh()
        self.update_status()

    def reset(self):
        g = self.grid
        root = dataset(True)
        g.original = {n.id:n.data["3"] for group in root.children for n in group.children}
        g.clear_filters()
        g.sort_by("0",None)
        g.reset_columns()
        g.set_nodes([root])
        g.select_node("1010")
        self.update_status()

    def change(self,key,value):
        g = self.grid
        idx = g.model.at(g.get_node(key)).siblingAtColumn(3)
        enabled = g.editing
        try:
            g.editing = True
            g.model.setData(idx,value)
        finally:
            g.editing = enabled

    def undo_row(self):
        g = self.grid
        n = g.get_selected_node()
        if n and g.modified(n):
            self.change(n.id,g.original[n.id])

    def discard_all(self):
        g = self.grid
        for n in list(g.model.records):
            if g.modified(n):
                self.change(n.id,g.original[n.id])

    def confirm(self):
        g = self.grid
        if self.accept.isEnabled():
            g.original = {n.id:n.data["3"] for n in g.model.records}
            g.view.viewport().update()
            self.update_status()

    def update_status(self,*args):
        g = self.grid
        leaves = g.model.records
        points = sum(round(n.data["3"]*100) for n in leaves)
        diff = BASE*(10000-points)//10000
        msg = ("Faltan " if diff>0 else "Exceso de ")+money(abs(diff)) if diff else "Distribución completa"
        color,bg = ("#a32f3b","#fff0f1") if diff else ("#126b51","#eaf8f2")
        self.validation.setStyleSheet(f"font-size:15px;color:{color};background:{bg};border-radius:6px;padding:9px 12px;")
        self.validation.setText(f"{msg}     ·     {percent(points/100)} asignado en total" + ("     ·     Ajusta el total al 100 % para confirmar." if diff else ""))
        changes = [n for n in leaves if g.modified(n)]
        n = g.get_selected_node()
        self.count.setText("1 cambio" if len(changes)==1 else f"{len(changes)} cambios")
        self.detail.setText(f"{n.text}    {percent(g.original[n.id])}  →  {percent(n.data['3'])}" if n in changes else "Doble clic en Distribución para editar")
        self.revert.setEnabled(n in changes)
        self.discard.setEnabled(bool(changes))
        self.accept.setEnabled(bool(changes) and not diff)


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
            window.change("1010",25)
            QTimer.singleShot(250,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("treegrid_edit_error.png"))) else 1))
        QTimer.singleShot(400,capture)
    sys.exit(app.exec())
