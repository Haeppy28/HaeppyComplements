from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QFont, QColor, QTextLayout, QTextCharFormat
from PySide6.QtWidgets import QStyle
from ..haeppytree.icons import draw_checkbox
from ..haeppytree.search import fold, ranges, SearchMode


def apply_font(font, style):
    for name, setter in (("bold", font.setBold), ("italic", font.setItalic),
                         ("underline", font.setUnderline), ("strikeout", font.setStrikeOut)):
        value = getattr(style, name)
        if value is not None:
            setter(value)
    return font


class StyledHierarchy:
    def paint_tree_style(self, p, opt, index, style):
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
        p.setFont(apply_font(font, style))
        p.setPen(QColor(style.foreground or color))
        textrect = r.adjusted(x+29-r.left(), 0, -24, 0)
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
        p.restore()
