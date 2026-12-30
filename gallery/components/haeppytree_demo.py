"""Interactive examples for HT-01."""
from dataclasses import replace
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QColor, QPixmap, QIcon
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QLineEdit, QCheckBox,
                               QPushButton, QColorDialog)
from haeppycomplements.powergrid.ui.paging_bar import combo, button, MUTED
from haeppycomplements.haeppytree import HaeppyTree, TreeNode, SearchMode
from haeppycomplements.haeppytree.icons import glyph


# Una lista representa una rama y un booleano representa una hoja.
ORG = ("ORG", "Grupo Andina", [
    ("COM", "Dirección comercial", [
        ("NOR", "Regional Norte", [
            ("A-101", "Ana López", True), ("A-102", "Luis Díaz", True),
            ("A-103", "María Pérez", False)]),
        ("SUR", "Regional Sur", [
            ("A-104", "Juan Ruiz", True), ("A-105", "Diana Gil", True)]),
        ("CEN", "Regional Centro", [
            ("A-106", "Sofía Castro", False), ("A-107", "Pedro Silva", False)])]),
    ("FIN", "Dirección financiera", [
        ("CON", "Contabilidad", [("A-108", "Carlos Ríos", True), ("A-109", "Laura Mejía", True)]),
        ("TES", "Tesorería", [("A-110", "Rosa Luna", True)])]),
    ("TH", "Talento humano", [
        ("NOM", "Nómina", [("A-111", "Sara Vélez", False), ("A-112", "Jorge Peña", False)])])
])
ACCESS = ("APP", "Perfil de analista", [
    ("OP", "Operaciones", [
        ("LIQ", "Liquidaciones", [("L-01", "Consultar", True), ("L-02", "Editar", True),
                                  ("L-03", "Aprobar", False)]),
        ("AJU", "Ajustes", [("J-01", "Consultar", True), ("J-02", "Registrar", False)]),
        ("IMP", "Importaciones", [("I-01", "Cargar archivo", False)])]),
    ("REP", "Reportes", [("R-01", "Consultar indicadores", True), ("R-02", "Exportar a Excel", True)]),
    ("ADM", "Administración", [("S-01", "Crear usuarios", False), ("S-02", "Asignar perfiles", False)])
])
OFF, PART, ON = Qt.Unchecked, Qt.PartiallyChecked, Qt.Checked
OUTLINE = "background:white;border:1px solid #d5dfec;border-radius:9px;"
TITLE = "font-size:18px;font-weight:600;"


def example(record, access):
    key, text, value = record
    if isinstance(value, list):
        return TreeNode(key, text, [example(c, access) for c in value])
    return TreeNode(key, text, checked=value, icon=glyph("access") if access else None)


class TreeDemo:
    def __init__(self, tabs, page, panel, label):
        self.tabs = tabs
        row = QHBoxLayout(page)
        row.setContentsMargins(0,20,0,0)
        row.setSpacing(16)
        left = panel(row, style=OUTLINE)
        row.setStretch(0,1)
        head = QHBoxLayout()
        left.addLayout(head)
        self.heading = label(head,"",TITLE)
        head.addStretch()
        t = self.tree = HaeppyTree(searchable=False, drag_drop=True)
        button(head,"Expandir todo","Desplegar todas las ramas",t.expand_all)
        button(head,"Contraer todo","Cerrar todas las ramas",t.collapse_all)
        self.search = QLineEdit(placeholderText="Buscar por nombre o código…")
        self.search.addAction(glyph("search"),QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.setStyleSheet("QLineEdit{border:1px solid #cdd9e8;border-radius:6px;padding:8px;color:#193453;} QLineEdit:focus{border-color:#2563eb;}")
        bar = QHBoxLayout()
        left.addLayout(bar)
        bar.addWidget(self.search,1)
        self.mode = combo(bar,["Filtrar y resaltar","Filtrar","Resaltar"],188)
        self.mode.setAccessibleName("Modo de búsqueda")
        self.tools = QWidget()
        styles = QHBoxLayout(self.tools)
        styles.setContentsMargins(0,0,0,0)
        styles.setSpacing(14)
        left.addWidget(self.tools)
        label(styles,"Resaltado",MUTED)
        for attr,title in [("background","Fondo"),("color","Texto")]:
            swatch = QPushButton(title)
            styles.addWidget(swatch)
            self.color_button(swatch,attr)
            swatch.clicked.connect(lambda _,b=swatch,a=attr:self.pick_color(b,a))
        styles.addStretch()
        for attr,title in [("bold","Negrita"),("italic","Cursiva"),("underline","Subrayado")]:
            check = QCheckBox(title)
            check.setStyleSheet("color:#193453;spacing:6px;font-size:14px;")
            styles.addWidget(check)
            check.toggled.connect(lambda value,a=attr:self.option(a,value))
        self.mode.currentTextChanged.connect(lambda _:self.filter_tree(self.search.text()))
        left.addWidget(t,1)
        self.empty = label(left,"Sin coincidencias. Prueba con otro nombre o código.",MUTED)
        self.empty.setAlignment(Qt.AlignCenter)
        left.setStretchFactor(self.empty,1)
        label(left,"","background:#e3ebf5;").setFixedHeight(1)
        self.summary = label(left,"",MUTED)

        side = QVBoxLayout()
        side.setSpacing(14)
        row.addLayout(side)
        options = panel(side,style=OUTLINE)
        options.parentWidget().setFixedWidth(290)
        label(options,"Ejemplo",TITLE)
        self.demo = combo(options,["Organización","Permisos por módulo"],256)
        for name,attr in [("Casillas triestado","checks"),("Arrastrar y soltar","movable")]:
            check = QCheckBox(name)
            check.setChecked(True)
            check.setStyleSheet("color:#193453;spacing:8px;")
            options.addWidget(check)
            check.toggled.connect(lambda value,a=attr:self.option(a,value))
        button(options,"Restablecer ejemplo","Recuperar los datos iniciales",self.reset)
        detail = panel(side,style=OUTLINE)
        detail.parentWidget().setFixedWidth(290)
        label(detail,"Nodo seleccionado",TITLE)
        self.name = label(detail,"","font-weight:600;color:#215ecb;")
        label(detail,"Ruta",MUTED)
        self.route = label(detail,"")
        self.route.setWordWrap(True)
        label(detail,"Estado",MUTED)
        self.state = label(detail,"")
        action = panel(side,style=OUTLINE)
        action.parentWidget().setFixedWidth(290)
        label(action,"Última acción",TITLE)
        self.note = label(action,"",MUTED)
        self.note.setWordWrap(True)
        side.addStretch()
        self.demo.currentIndexChanged.connect(self.reset)
        t.selectionChanged.connect(self.update_info)
        t.checkedNodesChanged.connect(lambda ids: self.report(f"{len(ids)} elementos marcados"))
        t.nodeMoved.connect(lambda n,old,i,dest,j:self.report(f"{n.text} → {dest.text} · posición {j+1}"))
        t.moveRejected.connect(lambda n,d,i,reason:self.report(reason))
        self.search.textChanged.connect(self.filter_tree)
        self.reset()
        for tab,entries in [
            ("Propiedades",[("Modalidades","Filtrar oculta los nodos ajenos a la búsqueda. Resaltar conserva todo el árbol. Filtrar y resaltar combina ambos efectos."),("Búsqueda","Busca por nombre o código sin distinguir tildes ni mayúsculas. Al limpiar se restaura la navegación."),
            ("Casillas triestado","Una rama incluye todas sus hojas, incluso las ocultas por la búsqueda. El contador indica marcadas / total."),
            ("Arrastrar y soltar","Se pausa al buscar. La raíz permanece fija y cada rama conserva sus descendientes.")]),
            ("Ejemplo",[("Organización","Busca lopez, limpia la búsqueda y marca Regional Norte. Arrastra a María Pérez sobre Regional Sur para trasladarla."),
            ("Permisos por módulo","Cambia de ejemplo y pulsa Espacio sobre Liquidaciones. Observa cómo cambia el estado de Operaciones."),
            ("Orden","Suelta junto al borde de una fila para reordenar. El centro de una carpeta recibe el nodo como hijo. Los cambios solo viven en memoria.")])]:
            view = QWidget()
            self.tabs.addTab(view,tab)
            layout = QVBoxLayout(view)
            for heading,body in entries:
                label(layout,heading,TITLE)
                label(layout,body).setWordWrap(True)
                layout.addSpacing(14)
            layout.addStretch()

    def color_button(self,btn,attr):
        color = QColor(getattr(self.tree.highlight,attr))
        pix = QPixmap(16,16)
        pix.fill(color)
        btn.setIcon(QIcon(pix))
        btn.setToolTip("Cambiar color · " + color.name())
        btn.setStyleSheet("QPushButton{background:white;color:#193453;border:1px solid #cedbee;border-radius:5px;padding:5px 9px;font-size:14px;} QPushButton:hover{border-color:#2563eb;}")

    def pick_color(self,btn,attr):
        color = QColorDialog.getColor(QColor(getattr(self.tree.highlight,attr)),self,"Color de "+btn.text().lower())
        if color.isValid():
            self.tree.set_highlight_style(replace(self.tree.highlight, **{attr:color.name()}))
            self.color_button(btn,attr)
            self.tree.view.viewport().update()

    def reset(self):
        access = self.demo.currentIndex()
        self.heading.setText("Permisos por módulo" if access else "Estructura organizacional")
        with QSignalBlocker(self.search), QSignalBlocker(self.tree):
            self.search.clear()
            self.tree.set_nodes([example(ACCESS if access else ORG, access)])
            key = "LIQ" if access else "NOR"
            self.tree.select_node(key)
            self.tree.expand_node(key)
        self.filter_tree("")

    def option(self, attr, value):
        if attr in ("bold","italic","underline"):
            self.tree.set_highlight_style(replace(self.tree.highlight, **{attr:value}))
            return
        if attr == "checks":
            self.tree.set_checkable(value)
        else:
            self.tree.set_drag_drop(value)
        self.update_info()

    def filter_tree(self,text):
        self.tree.set_search_mode(SearchMode(self.mode.currentText()))
        self.tools.setEnabled(self.tree.mode != SearchMode.FILTER)
        matches = self.tree.search(text)
        count = len(matches) if self.tree.query else None
        self.tree.view.viewport().update()
        if self.tree.mode == SearchMode.HIGHLIGHT and count == 0:
            self.report("0 coincidencias · Movimiento en pausa")
            self.empty.hide()
            self.tree.show()
            return
        self.empty.setVisible(count == 0)
        self.tree.setVisible(count != 0)
        msg = "Ejemplo cargado" if count is None else ("1 coincidencia" if count==1 else f"{count} coincidencias")
        self.report(msg if count is None else msg+" · Movimiento en pausa")

    def report(self,msg):
        self.note.setText(msg)
        self.update_info()

    def update_info(self,*args):
        t = self.tree
        root = t.get_nodes()[0]
        noun = "permisos" if self.demo.currentIndex() else "personas"
        total = f"{root.total} {noun}"
        if t.checks:
            total = f"{root.marked} de {total} " + ("marcados" if self.demo.currentIndex() else "marcadas")
        self.summary.setText(total + ("   ·   Marcar una rama incluye las hojas ocultas" if t.query and t.mode != SearchMode.HIGHLIGHT and t.checks else ""))
        n = t.get_selected_node()
        self.name.setText(f"{n.text}  ·  {n.id}" if n else "Sin selección")
        self.route.setText("  ›  ".join(i.text for i in (t.get_path(n.id) if n else [])) or "—")
        state = {OFF:"Sin marcar",ON:"Marcado",PART:"Parcial"}
        self.state.setText(f"{state[n.state]}  ·  {n.marked} de {n.total}" if n else "—")
