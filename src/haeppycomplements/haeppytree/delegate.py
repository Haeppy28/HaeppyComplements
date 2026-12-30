from PySide6.QtCore import Qt, QRectF, QPointF, QMimeData
from PySide6.QtGui import (QPainter, QFont, QColor, QPen, QTextLayout, QTextCharFormat, QDrag)
from PySide6.QtWidgets import QTreeView, QStyledItemDelegate, QStyle, QAbstractItemView, QFrame
from .icons import glyph, draw_checkbox
from .search import fold, ranges, SearchMode


class TreeDelegate(QStyledItemDelegate):
    def editorEvent(self, *args):
        return False

    def paint(self, p, opt, index):
        tree = self.parent().tree
        item = index.internalPointer()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect
        y = r.center().y()
        selected = bool(opt.state & QStyle.State_Selected)
        if selected or opt.state & QStyle.State_MouseOver:
            p.fillRect(r, QColor(tree.theme.selection if selected else tree.theme.hover))
        color = tree.theme.selected_text if selected else tree.theme.text
        x = r.left() + 3
        if not item.enabled:
            p.setOpacity(0.45)
        if tree.checks and item.checkable:
            draw_checkbox(p, QRectF(x, y-8, 16, 16), item.state, vars(tree.theme))
            x += 26
        icon = "root" if not tree.model.parents[item] else "folder" if item.branch else "person"
        (item.icon or tree.view.icons[icon]).paint(p, x, y-10, 20, 20)
        font = QFont(opt.font)
        if tree.theme.font_family:
            font.setFamily(tree.theme.font_family)
        font.setPixelSize(tree.theme.font_size)
        font.setWeight(QFont.DemiBold if item.branch else QFont.Normal)
        p.setFont(font)
        p.setPen(QColor(color))
        show_count = item.branch and tree.checks and tree.show_counts
        count = f"{item.marked} / {item.total}"
        count_width = max(55, p.fontMetrics().horizontalAdvance(count) + 5) if show_count else 0
        textrect = r.adjusted(x+29-r.left(), 0, -count_width-24, 0)
        text = item.text
        if tree.query and tree.query in fold(item.id):
            text += "  ·  " + item.id
        text = p.fontMetrics().elidedText(text, Qt.ElideRight, textrect.width())
        if tree.query and tree.mode != SearchMode.FILTER and tree.query in fold(text):
            layout = QTextLayout(text, font)
            fmt = QTextCharFormat()
            fmt.setBackground(QColor(tree.highlight.background))
            fmt.setForeground(QColor(tree.highlight.color))
            if tree.highlight.bold:
                fmt.setFontWeight(QFont.Bold)
            fmt.setFontItalic(tree.highlight.italic)
            fmt.setFontUnderline(tree.highlight.underline)
            spans = []
            for start, length in ranges(text, tree.query):
                span = QTextLayout.FormatRange()
                span.start, span.length, span.format = start, length, fmt
                spans.append(span)
            layout.setFormats(spans)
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
        if show_count:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(tree.theme.count_background if item.marked else "#eff3f8"))
            box = QRectF(r.right()-10-count_width, y-10, count_width, 21)
            p.drawRoundedRect(box, 10, 10)
            font.setPixelSize(12)
            p.setFont(font)
            p.setPen(QColor(tree.theme.count_text if item.marked else "#62748b"))
            p.drawText(box, Qt.AlignCenter, count)
        p.restore()


class TreeView(QTreeView):
    def __init__(self, tree):
        super().__init__(tree)
        self.tree = tree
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
        self.setItemDelegate(TreeDelegate(self))
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.icons = {k:glyph(k) for k in ("root", "folder", "person", "access")}
        self.apply_style()

    def apply_style(self):
        style = self.tree.theme
        self.setIndentation(style.indent)
        self.setStyleSheet("""
            QTreeView{background:white;border:none;outline:none;show-decoration-selected:1;}
            QTreeView::item{height:36px;border:0;}
            QTreeView::item:selected{background:#e9f1ff;}
            QTreeView::item:hover:!selected{background:#f4f8fe;}
            QScrollBar:vertical{width:8px;background:transparent;}
            QScrollBar::handle:vertical{background:#bdcde1;border-radius:4px;min-height:30px;}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        """.replace("white", style.background).replace("36px", f"{style.row_height}px")
           .replace("#e9f1ff", style.selection).replace("#f4f8fe", style.hover)
           .replace("#bdcde1", style.scrollbar))
        self.doItemsLayout()

    def drawBranches(self, p, rect, index):
        if not self.model().hasChildren(index):
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        style = self.tree.theme
        icon = style.collapse_icon if self.isExpanded(index) else style.expand_icon
        if icon:
            icon.paint(p, rect.right()-19, rect.center().y()-8, 16, 16)
            p.restore()
            return
        p.translate(rect.right()-10, rect.center().y())
        if self.isExpanded(index):
            p.rotate(90)
        p.setPen(QPen(QColor("#4b6789"), 1.7, Qt.SolidLine, Qt.RoundCap))
        p.drawPolyline([QPointF(-2,-4), QPointF(2,0), QPointF(-2,4)])
        p.restore()

    def toggle(self, node):
        if self.tree.checks and node and node.checkable and node.enabled:
            self.tree.set_checked(node.id, not node.checked)

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        index = self.indexAt(pos)
        if index.column() == 0 and self.tree.checks and event.button() == Qt.LeftButton:
            node = index.internalPointer()
            if node.enabled and node.checkable and 1 <= pos.x()-self.visualRect(index).left() <= 21:
                self.setCurrentIndex(index)
                self.toggle(node)
                event.accept()
                return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space and self.tree.checks:
            self.toggle(self.tree.get_selected_node())
            return
        super().keyPressEvent(event)

    indicator = None

    def startDrag(self, actions):
        node = self.tree.get_selected_node()
        if not node or not node.draggable or not self.tree.get_parent(node.id):
            return
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(node.id)
        drag.setMimeData(mime)
        drag.setPixmap(self.viewport().grab(self.visualRect(self.currentIndex())))
        drag.exec(Qt.MoveAction)
        drag.deleteLater()
        self.indicator = None
        self.viewport().update()

    def _local_drag(self, event):
        source = event.source()
        return isinstance(source, TreeView) and source.tree is self.tree and self.dragEnabled()

    def dragEnterEvent(self, event):
        if self._local_drag(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def destination(self, pos, node):
        index = self.indexAt(pos)
        if not index.isValid():
            return None
        target = index.internalPointer()
        rect = self.visualRect(index)
        if rect.top()+7 <= pos.y() <= rect.bottom()-7:
            self.indicator = rect.adjusted(1,1,-2,-2)
            return target, None
        parent = self.tree.model.parents[target]
        if not parent:
            return None
        after = pos.y() > rect.center().y()
        rect.setTop(rect.bottom() if after else rect.top())
        rect.setHeight(1)
        self.indicator = rect
        row = index.row() + int(after)
        if self.tree.model.parents[node] is parent and self.tree.model.rows[node] < row:
            row -= 1
        return parent, row

    def dragMoveEvent(self, event):
        self.indicator = None
        pos = event.position().toPoint()
        node = self.tree.get_node(event.mimeData().text())
        if self._local_drag(event) and node and self.destination(pos, node):
            event.acceptProposedAction()
            bar = self.verticalScrollBar()
            if pos.y() < 15 or pos.y() > self.height()-15:
                bar.setValue(bar.value() + (-12 if pos.y() < 15 else 12))
        else:
            event.ignore()
        self.viewport().update()

    def dragLeaveEvent(self, event):
        self.indicator = None
        self.viewport().update()
        event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.indicator:
            painter = QPainter(self.viewport())
            painter.setPen(QPen(QColor(self.tree.theme.drop_indicator), 2))
            painter.drawRect(self.indicator)
            painter.end()

    def dropEvent(self, event):
        node = self.tree.get_node(event.mimeData().text())
        target = self.destination(event.position().toPoint(), node) if self._local_drag(event) and node else None
        self.indicator = None
        self.viewport().update()
        if target and self.tree.move_node(node.id, target[0].id, target[1]):
            event.setDropAction(Qt.MoveAction)
            event.accept()
        else:
            event.ignore()
