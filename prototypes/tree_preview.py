"""HT-01 · Maqueta interactiva aislada. Datos de demostración en memoria."""
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from gallery.main import Gallery, CAPTURE, label, panel
from haeppycomplements.powergrid.ui.icons import draw_checkbox
from haeppycomplements.powergrid.ui.paging_bar import combo, button, MUTED
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, Signal, QSignalBlocker
from PySide6.QtGui import QPainter, QFont, QColor, QPen, QIcon, QPixmap, QTextLayout, QTextCharFormat
from PySide6.QtWidgets import (QApplication, QAbstractItemView, QTreeWidget,
    QTreeWidgetItem, QStyledItemDelegate, QStyle, QLabel, QLineEdit, QCheckBox, QColorDialog, QPushButton,
    QWidget, QHBoxLayout, QVBoxLayout, QFrame)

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


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))


def children(item):
    return [item.child(i) for i in range(item.childCount())]


def walk(item):
    yield item
    for child in children(item):
        yield from walk(child)


def path(item):
    parts = []
    while item is not None:
        parts.append(item)
        item = item.parent()
    return parts[::-1]


def glyph(kind):
    pix = QPixmap(40, 40)
    pix.fill(Qt.transparent)
    pix.setDevicePixelRatio(2)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#52769f" if kind in ("person", "search") else "#326ad5"), 1.45,
                  Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "search":
        p.drawEllipse(QRectF(3, 3, 11, 11))
        p.drawLine(13, 13, 17, 17)
    elif kind == "person":
        p.drawEllipse(QRectF(7, 2, 6, 6))
        p.drawArc(QRectF(4, 11, 12, 12), 0, 180*16)
    elif kind == "root":
        p.drawRoundedRect(QRectF(4, 2, 12, 16), 2, 2)
        for y in (6, 10, 14):
            p.drawLine(7, y, 8, y)
            p.drawLine(12, y, 13, y)
    elif kind == "access":
        p.drawEllipse(QRectF(2, 8, 9, 9))
        p.drawLine(10, 10, 17, 3)
        p.drawLine(14, 6, 17, 9)
    else:
        p.setBrush(QColor("#e5efff"))
        p.drawRoundedRect(QRectF(2, 4, 8, 7), 1.5, 1.5)
        p.drawRoundedRect(QRectF(2, 6, 16, 10), 1.5, 1.5)
    p.end()
    return QIcon(pix)


class Rows(QStyledItemDelegate):
    def editorEvent(self, *args):
        return False

    def paint(self, p, opt, index):
        tree = self.parent()
        item = tree.itemFromIndex(index)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect
        y = r.center().y()
        selected = bool(opt.state & QStyle.State_Selected)
        if selected or opt.state & QStyle.State_MouseOver:
            p.fillRect(r, QColor("#e9f1ff" if selected else "#f4f8fe"))
        color = "#174fae" if selected else "#193453"
        x = r.left() + 3
        if tree.checks:
            draw_checkbox(p, QRectF(x, y-8, 16, 16), item.checkState(0), {"input_border": "#b5c5da"})
            x += 26
        icon = "root" if not item.parent() else "folder" if item.branch else tree.leaf_icon
        tree.icons[icon].paint(p, x, y-10, 20, 20)
        font = QFont(opt.font)
        font.setPixelSize(15)
        font.setWeight(QFont.DemiBold if item.branch else QFont.Normal)
        p.setFont(font)
        p.setPen(QColor(color))
        textrect = r.adjusted(x+29-r.left(), 0, -79, 0)
        text = item.text(0)
        if tree.query and tree.query in fold(item.key):
            text += "  ·  " + item.key
        text = p.fontMetrics().elidedText(text, Qt.ElideRight, textrect.width())
        if tree.query and tree.mode != "Filtrar" and tree.query in fold(text):
            layout = QTextLayout(text, font)
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(tree.background))
            fmt.setForeground(QColor(tree.foreground))
            if tree.bold:
                fmt.setFontWeight(QFont.Bold)
            fmt.setFontItalic(tree.italic)
            fmt.setFontUnderline(tree.underline)
            ranges = []
            normalized = fold(text)
            start = normalized.find(tree.query)
            while start >= 0:
                span = QTextLayout.FormatRange()
                span.start, span.length, span.format = start, len(tree.query), fmt
                ranges.append(span)
                start = normalized.find(tree.query, start + span.length)
            layout.setFormats(ranges)
            layout.beginLayout()
            line = layout.createLine()
            line.setLineWidth(textrect.width())
            layout.endLayout()
            p.save()
            p.setClipRect(textrect)
            layout.draw(p, QPointF(textrect.left(), textrect.top()+(textrect.height()-line.height())/2))
            p.restore()
        else:
            p.drawText(textrect, Qt.AlignVCenter, text)
        if item.branch and tree.checks:
            count = f"{item.marked} / {item.total}"
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#dceaff" if item.marked else "#eff3f8"))
            box = QRectF(r.right()-65, y-10, 55, 21)
            p.drawRoundedRect(box, 10, 10)
            font.setPixelSize(12)
            p.setFont(font)
            p.setPen(QColor("#2259b4" if item.marked else "#62748b"))
            p.drawText(box, Qt.AlignCenter, count)
        p.restore()


class Tree(QTreeWidget):
    changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setHeaderHidden(True)
        self.setUniformRowHeights(True)
        self.setIndentation(24)
        self.setMouseTracking(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDragDropOverwriteMode(False)
        self.setAutoExpandDelay(600)
        self.setDropIndicatorShown(True)
        self.setItemDelegate(Rows(self))
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setStyleSheet("""
            QTreeWidget{background:white;border:none;outline:none;show-decoration-selected:1;}
            QTreeWidget::item{height:36px;border:0;}
            QTreeWidget::item:selected{background:#e9f1ff;}
            QTreeWidget::item:hover:!selected{background:#f4f8fe;}
            QScrollBar:vertical{width:8px;background:transparent;}
            QScrollBar::handle:vertical{background:#bdcde1;border-radius:4px;min-height:30px;}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        """)
        self.checks = True
        self.movable = True
        self.query = ""
        self.mode = "Filtrar y resaltar"
        self.background = "#cce4ff"
        self.foreground = "#123e88"
        self.bold = self.italic = self.underline = False
        self.icons = {k:glyph(k) for k in ("root", "folder", "person", "access")}

    def drawBranches(self, p, rect, index):
        if not self.model().hasChildren(index):
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(rect.right()-10, rect.center().y())
        if self.isExpanded(index):
            p.rotate(90)
        p.setPen(QPen(QColor("#4b6789"), 1.7, Qt.SolidLine, Qt.RoundCap))
        p.drawPolyline([QPointF(-2,-4), QPointF(2,0), QPointF(-2,4)])
        p.restore()

    def load(self, data):
        self.clear()
        self.nodes = {}
        self.query = ""
        self.leaf_icon = "person" if data is ORG else "access"

        def add(parent, record):
            key, text, content = record
            item = QTreeWidgetItem(parent, [text])
            item.key = key
            item.branch = isinstance(content, list)
            self.nodes[key] = item
            item.setData(0, Qt.UserRole, key)
            item.setToolTip(0, f"{text} · {key}")
            flags = Qt.ItemIsSelectable | Qt.ItemIsEnabled | Qt.ItemIsUserCheckable
            if parent is not self:
                flags |= Qt.ItemIsDragEnabled
            if item.branch:
                flags |= Qt.ItemIsDropEnabled
            item.setFlags(flags)
            item.setCheckState(0, ON if content is True else OFF)
            if item.branch:
                for child in content:
                    add(item, child)
            return item

        self.root = add(self, data)
        self.refresh()
        self.focus_node(self.nodes["NOR" if data is ORG else "LIQ"])
        self.currentItem().setExpanded(True)
        self.setDragEnabled(self.movable)

    def focus_node(self, item):
        for parent in path(item)[:-1]:
            parent.setExpanded(True)
        self.setCurrentItem(item)

    def refresh(self):
        for node in reversed(list(walk(self.root))):
            if node.branch:
                node.total = sum(c.total for c in children(node))
                node.marked = sum(c.marked for c in children(node))
                state = OFF if not node.marked else ON if node.marked == node.total else PART
                node.setCheckState(0, state)
            else:
                node.total = 1
                node.marked = int(node.checkState(0) == ON)
        self.viewport().update()

    def toggle(self, node):
        if not self.checks:
            return
        state = OFF if node.checkState(0) == ON else ON
        for item in walk(node):
            if not item.branch:
                item.setCheckState(0, state)
        self.refresh()
        self.changed.emit(("Marcado" if state == ON else "Desmarcado") + " · " + node.text(0))

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        node = self.itemAt(pos)
        if node and self.checks and event.button() == Qt.LeftButton:
            if 1 <= pos.x()-self.visualItemRect(node).left() <= 21:
                self.setCurrentItem(node)
                self.toggle(node)
                event.accept()
                return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space and self.currentItem():
            self.toggle(self.currentItem())
            return
        super().keyPressEvent(event)

    def search(self, text):
        query = fold(text.strip())
        if not query and not self.query:
            return None
        if not self.query and query:
            self.before = {k for k,n in self.nodes.items() if n.isExpanded()}
            self.previous = self.currentItem()
        self.query = query
        self.setDragEnabled(self.movable and not query)
        if query:
            matches = [n for n in walk(self.root) if query in fold(n.text(0)) or query in fold(n.key)]
            visible = {i.key for n in matches for i in path(n)+list(walk(n))}
            for n in self.nodes.values():
                n.setHidden(self.mode != "Resaltar" and n.key not in visible)
                if n.branch and not n.isHidden():
                    n.setExpanded(True)
            self.setCurrentItem(matches[0] if matches else None)
            self.scrollToTop()
            return len(matches)
        for key,n in self.nodes.items():
            n.setHidden(False)
            n.setExpanded(key in self.before)
        self.setCurrentItem(self.previous)
        return None

    def move_node(self, node, dest, index):
        if (not self.movable or self.query or node is self.root or not dest.branch
                or node in path(dest) or not 0 <= index <= dest.childCount()):
            return False
        old = node.parent()
        start = old.indexOfChild(node)
        if old is dest and start < index:
            index -= 1
        if old is dest and index == start:
            return False
        expanded = [c for c in walk(node) if c.isExpanded()]
        with QSignalBlocker(self):
            old.takeChild(start)
            dest.insertChild(index, node)
            for c in expanded:
                c.setExpanded(True)
            self.focus_node(node)
            self.refresh()
        self.changed.emit(f"{node.text(0)} → {dest.text(0)} · posición {index+1}")
        return True

    def startDrag(self, actions):
        from PySide6.QtGui import QDrag
        node = self.currentItem()
        if node and node is not self.root and self.movable and not self.query:
            drag = QDrag(self)
            drag.setMimeData(self.mimeData([node]))
            drag.setPixmap(self.viewport().grab(self.visualItemRect(node)))
            drag.exec(Qt.MoveAction)
            drag.deleteLater()

    def dropEvent(self, event):
        target = self.itemAt(event.position().toPoint())
        node = self.currentItem()
        zone = self.dropIndicatorPosition()
        if event.source() != self or not target or not node:
            event.ignore()
            return
        if zone == QAbstractItemView.OnItem:
            dest, index = target, target.childCount()
        elif target.parent() and zone in (QAbstractItemView.AboveItem, QAbstractItemView.BelowItem):
            dest = target.parent()
            index = dest.indexOfChild(target) + int(zone == QAbstractItemView.BelowItem)
        else:
            event.ignore()
            return
        if self.move_node(node, dest, index):
            event.setDropAction(Qt.MoveAction)
            event.accept()
        else:
            event.ignore()


class TreeGallery(Gallery):
    def _choose_demo(self, event):
        pass

    def _show_demo(self, number):
        self.resize(1340, 880)
        self.caption.setText("Prototipo visual   ·   HT-01")
        grid, title = [w for w in self.findChildren(QLabel) if w.text()=="PowerGrid"]
        tree_label = next(w for w in self.findChildren(QLabel) if w.text()=="HaeppyTree")
        grid.setStyleSheet(tree_label.styleSheet())
        grid.setToolTip("")
        grid.unsetCursor()
        tree_label.setStyleSheet("padding:9px 14px;border-radius:6px;background:#2563eb;color:white;font-weight:600;")
        title.setText("HaeppyTree")
        page = QWidget()
        self.tabs.addTab(page, "Vista previa")
        row = QHBoxLayout(page)
        row.setContentsMargins(0,20,0,0)
        row.setSpacing(16)
        left = panel(row, style=OUTLINE)
        row.setStretch(0,1)
        head = QHBoxLayout()
        left.addLayout(head)
        self.heading = label(head,"",TITLE)
        head.addStretch()
        t = self.tree = Tree()
        button(head,"Expandir todo","Desplegar todas las ramas",t.expandAll)
        button(head,"Contraer todo","Cerrar todas las ramas",t.collapseAll)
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
        for attr,title in [("background","Fondo"),("foreground","Texto")]:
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
        t.currentItemChanged.connect(self.update_info)
        t.changed.connect(self.report)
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
        color = QColor(getattr(self.tree,attr))
        pix = QPixmap(16,16)
        pix.fill(color)
        btn.setIcon(QIcon(pix))
        btn.setToolTip("Cambiar color · " + color.name())
        btn.setStyleSheet("QPushButton{background:white;color:#193453;border:1px solid #cedbee;border-radius:5px;padding:5px 9px;font-size:14px;} QPushButton:hover{border-color:#2563eb;}")

    def pick_color(self,btn,attr):
        color = QColorDialog.getColor(QColor(getattr(self.tree,attr)),self,"Color de "+btn.text().lower())
        if color.isValid():
            setattr(self.tree,attr,color.name())
            self.color_button(btn,attr)
            self.tree.viewport().update()

    def reset(self):
        access = self.demo.currentIndex()
        self.heading.setText("Permisos por módulo" if access else "Estructura organizacional")
        with QSignalBlocker(self.search), QSignalBlocker(self.tree):
            self.search.clear()
            self.tree.load(ACCESS if access else ORG)
        self.filter_tree("")

    def option(self, attr, value):
        setattr(self.tree,attr,value)
        self.tree.setDragEnabled(self.tree.movable and not self.tree.query)
        self.tree.viewport().update()
        self.update_info()

    def filter_tree(self,text):
        self.tree.mode = self.mode.currentText()
        self.tools.setEnabled(self.tree.mode != "Filtrar")
        count = self.tree.search(text)
        self.tree.viewport().update()
        if self.tree.mode == "Resaltar" and count == 0:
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
        root = t.root
        noun = "permisos" if self.demo.currentIndex() else "personas"
        total = f"{root.total} {noun}"
        if t.checks:
            total = f"{root.marked} de {total} " + ("marcados" if self.demo.currentIndex() else "marcadas")
        self.summary.setText(total + ("   ·   Marcar una rama incluye las hojas ocultas" if t.query and t.mode != "Resaltar" and t.checks else ""))
        n = t.currentItem()
        self.name.setText(f"{n.text(0)}  ·  {n.key}" if n else "Sin selección")
        self.route.setText("  ›  ".join(i.text(0) for i in path(n)) or "—")
        state = {OFF:"Sin marcar",ON:"Marcado",PART:"Parcial"}
        self.state.setText(f"{state[n.checkState(0)]}  ·  {n.marked} de {n.total}" if n else "—")


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = TreeGallery()
    window.setAttribute(Qt.WA_DontShowOnScreen,CAPTURE)
    window.show()
    if CAPTURE:
        def capture():
            window.grab().save(str(HERE.with_suffix(".png")))
            window.search.setText("regional")
            QTimer.singleShot(200,lambda:app.exit(0 if window.grab().save(str(HERE.with_name("tree_preview_search.png"))) else 1))
        QTimer.singleShot(350,capture)
    sys.exit(app.exec())
