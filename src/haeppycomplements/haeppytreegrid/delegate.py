from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QFont
from PySide6.QtWidgets import QStyle, QLineEdit, QComboBox, QDateEdit
from .conditional_styles import apply_font, StyledHierarchy
from ..haeppytree.delegate import TreeDelegate


class GridDelegate(TreeDelegate, StyledHierarchy):
    def createEditor(self,parent,option,index):
        column = self.parent().tree._columns[index.column()]
        if column.type in ("combo","checkbox"):
            editor = QComboBox(parent)
            if column.type == "checkbox":
                editor.addItem("Sí",True)
                editor.addItem("No",False)
            else:
                for item in column.items:
                    editor.addItem(str(item),item)
            return editor
        if column.type in ("date","datetime"):
            editor = QDateEdit(parent)
            editor.setCalendarPopup(True)
            editor.setDisplayFormat(column.effective_format)
            return editor
        return QLineEdit(parent)

    def updateEditorGeometry(self,editor,option,index):
        editor.setGeometry(option.rect)

    def setEditorData(self,editor,index):
        value = index.data(Qt.EditRole)
        if isinstance(editor,QComboBox):
            editor.setCurrentIndex(editor.findData(value))
        elif isinstance(editor,QDateEdit):
            from ..powergrid.core.formatting import parse_date
            date = parse_date(value,editor.displayFormat())
            if date:
                editor.setDate(date)
        else:
            editor.setText("" if value is None else str(value))
            editor.selectAll()

    def setModelData(self,editor,model,index):
        if isinstance(editor,QComboBox):
            value = editor.currentData()
        elif isinstance(editor,QDateEdit):
            value = editor.date().toPython()
        else:
            value = editor.text()
        model.setData(index,value)

    def paint(self,p,opt,index):
        n = index.internalPointer()
        grid = self.parent().tree
        r = opt.rect
        p.save()
        style = grid._conditional.resolve(*grid._rule_args(n, index.column()))
        if not index.column() and style and style.background:
            p.fillRect(r, QColor(style.background))
        if opt.state & QStyle.State_Selected:
            p.fillRect(r,QColor(grid.theme.selection))
        elif n.branch:
            p.fillRect(r,QColor("#edf4ff" if not grid.model.parents[n] else "#f5f8fc"))
        if not index.column():
            if style and not n.branch:
                self.paint_tree_style(p,opt,index,style)
            else:
                super().paint(p,opt,index)
        else:
            font = QFont(opt.font)
            font.setPixelSize(14)
            font.setWeight(QFont.DemiBold if n.branch else QFont.Normal)
            p.setFont(font)
            progress = grid._progress.get(index.column())
            if style or progress:
                if style and style.background:
                    p.fillRect(r.adjusted(0,0,0,-1), QColor(style.background))
                if style:
                    p.setFont(apply_font(font, style))
                if progress:
                    progress.paint(p, r.adjusted(9,0,-10,0), grid.model.cell(n,index.column()), style)
                if not progress or progress.show_value:
                    self._draw_text(p,r,index,(style and style.foreground) or grid.theme.text)
            else:
                self.paint_value(p,r,index)
        p.setPen(QColor("#e4ebf4"))
        p.drawLine(r.bottomLeft(),r.bottomRight())
        p.restore()

    def paint_value(self,p,r,index):
        grid = self.parent().tree
        self._draw_text(p,r,index,grid.theme.text)

    def _draw_text(self,p,r,index,color):
        grid = self.parent().tree
        box = r.adjusted(9,0,-10,0)
        alignment = grid._columns[index.column()].effective_alignment
        horizontal = {"right":Qt.AlignRight, "center":Qt.AlignHCenter, "left":Qt.AlignLeft}[alignment]
        p.setPen(QColor(color))
        text = p.fontMetrics().elidedText(index.data() or "",Qt.ElideRight,box.width())
        p.drawText(box, Qt.AlignVCenter | horizontal,text)
