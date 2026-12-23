"""GridDelegate: painting (badges, checkboxes, selection bar) and editors."""

from datetime import date
from typing import Callable, Dict

from PySide6.QtCore import QDate, QEvent, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPalette, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QLineEdit, QStyle, QStyledItemDelegate,
    QStyleOptionViewItem,
)

from ..ui.icons import draw_checkbox
from .model import BADGE_ROLE
from .group_proxy import GroupProxyModel

CHECK_SIZE = 16
BADGE_HEIGHT = 18
BADGE_PADDING = 8
SELECTION_BAR_WIDTH = 3


def _elide(fm, text: str, width: int) -> str:
    """Elide ``text`` only when it does not fit (Qt elides exact fits)."""
    if fm.horizontalAdvance(text) <= width:
        return text
    return fm.elidedText(text, Qt.TextElideMode.ElideRight, width)


class GridDelegate(QStyledItemDelegate):
    """Single delegate of the grid.

    * paints the 3 px accent bar on the first visible cell of the selected row;
    * draws a thin separator under every row;
    * draws badge pills and checkboxes with the theme tokens;
    * provides the date, number and combo editors of editable columns.
    """

    def __init__(self, tokens_getter: Callable[[], Dict[str, str]], parent=None, conditional=None):
        super().__init__(parent)
        self._tokens = tokens_getter
        self._conditional = conditional

    # ---- helpers --------------------------------------------------------
    def _model_column(self, index):
        if not index.isValid():
            return None
        model = index.model()
        if isinstance(model, GroupProxyModel):
            model = model.sourceModel()
        source = model.sourceModel() if hasattr(model, "sourceModel") else model
        return source.get_column(index.column()) if source is not None else None

    def _first_visible_logical(self, view) -> int:
        header = view.horizontalHeader()
        for visual in range(header.count()):
            logical = header.logicalIndex(visual)
            if not header.isSectionHidden(logical):
                return logical
        return 0

    @staticmethod
    def check_rect(cell_rect) -> QRectF:
        """Checkbox rectangle centered in a cell."""
        x = cell_rect.left() + (cell_rect.width() - CHECK_SIZE) / 2.0
        y = cell_rect.top() + (cell_rect.height() - CHECK_SIZE) / 2.0
        return QRectF(x, y, CHECK_SIZE, CHECK_SIZE)

    # ---- painting ---------------------------------------------------------
    def _format(self, opt, index):
        engine = self._conditional
        if (engine is None or index.column() not in engine.by_column
                or opt.state & QStyle.StateFlag.State_Selected):
            return None
        model = index.model()
        row = index.row()
        if hasattr(model, "source_row"):
            row = model.source_row(row)
            model = model.sourceModel()
        result = engine.resolve(model, row, index.column())
        if result:
            font = opt.font
            if result.bold is not None:
                font.setWeight(QFont.Weight.DemiBold if result.bold else QFont.Weight.Normal)
            if result.italic is not None:
                font.setItalic(result.italic)
            if result.underline is not None:
                font.setUnderline(result.underline)
            if result.strikeout is not None:
                font.setStrikeOut(result.strikeout)
            opt.font = font
        return result

    def _paint_formatted(self, painter, opt, fmt, text):
        painter.save()
        rect = opt.rect
        if fmt.background:
            painter.fillRect(rect.adjusted(0, 0, 0, -1), QColor(fmt.background))
        elif opt.backgroundBrush.style() != Qt.BrushStyle.NoBrush:
            painter.fillRect(rect, opt.backgroundBrush)
        if text:
            painter.setFont(opt.font)
            color = QColor(fmt.foreground) if fmt.foreground else opt.palette.color(QPalette.ColorRole.Text)
            painter.setPen(color)
            area = rect.adjusted(10, 0, -10, 0)
            painter.drawText(area, opt.displayAlignment, _elide(painter.fontMetrics(), text, area.width()))
        painter.restore()

    def _paint_group(self, painter, option, index, kind, path):
        engine = index.model().engine
        node = engine.nodes[path]
        depth = node.level
        config = engine.config
        style = engine.style(depth)
        tokens = self._tokens()
        dark = QColor(tokens.get("surface", "#ffffff")).lightness() < 128
        background = style.background or (tokens["header_bg"] if dark else
                                          "#f2f5fa" if depth else "#edf4ff")
        text = style.foreground or (tokens["text"] if dark else "#153768")
        rect = option.rect
        inner = rect.adjusted(10, 0, -10, 0)
        col = index.column()
        key = engine.grid.model.get_column(col).key
        header = engine.grid.header
        visible = [header.logicalIndex(i) for i in range(header.count())
                   if not header.isSectionHidden(header.logicalIndex(i))]
        footer = kind == "footer"
        show = engine.option(depth, "show_subtotals")
        position = engine.option(depth, "subtotal_position")
        labels = engine.labels[path] if show and (footer or position != "footer") else {}
        fmt = None
        if key in labels and self._conditional:
            fmt = self._conditional.resolve(None, path, col, node.subtotals)
        painter.save()
        painter.setClipRect(rect)
        painter.fillRect(rect, QColor((fmt and fmt.background) or background))
        font = painter.font()
        font.setPixelSize(style.font_size)
        font.setWeight(QFont.Weight.DemiBold if style.bold else QFont.Weight.Normal)
        font.setItalic(style.italic)
        painter.setFont(font)
        left = Qt.AlignVCenter | Qt.AlignLeft
        if fmt:
            if fmt.bold is not None:
                font.setBold(fmt.bold)
            if fmt.italic is not None:
                font.setItalic(fmt.italic)
            font.setUnderline(bool(fmt.underline))
            font.setStrikeOut(bool(fmt.strikeout))
            painter.setFont(font)
        if col == visible[0]:
            x = inner.left() + depth * config.indent
            if not footer:
                slot = QRect(x, rect.top(), 18, rect.height())
                icon = config.expanded_icon if node.expanded else config.collapsed_icon
                if icon is not None and not icon.isNull():
                    icon.paint(painter, QRect(x, rect.center().y() - 8, 16, 16))
                else:
                    painter.save()
                    painter.setPen(QColor(style.icon_color or tokens["accent"]))
                    painter.translate(slot.center())
                    if node.expanded:
                        painter.rotate(90)
                    painter.drawText(QRect(-9, -10, 18, 20), Qt.AlignCenter, ">")
                    painter.restore()
            painter.setPen(QColor((fmt and fmt.foreground) or text))
            inner.setLeft(x + (0 if footer else 25))
            title = ("Subtotal " if footer else "") + engine.titles[path]
            if engine.option(depth, "show_count") and (
                    len(visible) == 1 or engine.grid.model.get_column(visible[1]).key in labels):
                title += " · " + engine.counts[path]
            if key in labels:
                title += " · " + labels[key]
            painter.drawText(inner, left, _elide(painter.fontMetrics(), title, inner.width()))
        elif key in labels:
            color = style.subtotal_color or style.foreground or (
                "#475974" if depth and not dark else text)
            painter.setPen(QColor((fmt and fmt.foreground) or color))
            painter.drawText(inner, Qt.AlignVCenter | Qt.AlignRight, labels[key])
        elif col in visible[1:2] and engine.option(depth, "show_count"):
            painter.setPen(QColor(style.count_color or (tokens["muted"] if dark else "#506889")))
            painter.drawText(inner, left, engine.counts[path])
        if style.border_color:
            painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor(style.border_color))
        painter.restore()

    def paint(self, painter, option, index):
        model = index.model()
        if isinstance(model, GroupProxyModel):
            kind, ref = model.entries[index.row()]
            if kind != "data":
                self._paint_group(painter, option, index, kind, ref)
                return
            if index.column() == self._first_visible_logical(option.widget):
                option = QStyleOptionViewItem(option)
                config = model.engine.config
                option.rect = option.rect.adjusted(config.indent * len(config.levels), 0, 0, 0)
            index = model.mapToSource(index)
        cdef = self._model_column(index)
        tokens = self._tokens()
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = option.widget
        style = widget.style() if widget is not None else None
        ctype = cdef.type if cdef is not None else "text"

        fmt = self._format(opt, index)
        if ctype == "badge" or ctype == "checkbox":
            opt.text = ""
            opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
            if fmt:
                self._paint_formatted(painter, opt, fmt, "")
            elif style is not None:
                style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
            if ctype == "badge":
                self._paint_badge(painter, opt if fmt else option, index, cdef, tokens, fmt)
            else:
                state = index.data(Qt.ItemDataRole.CheckStateRole)
                enabled = bool(index.flags() & Qt.ItemFlag.ItemIsUserCheckable)
                draw_checkbox(painter, self.check_rect(option.rect), state, tokens, enabled)
        elif fmt:
            self._paint_formatted(painter, opt, fmt, opt.text)
        else:
            super().paint(painter, option, index)

        painter.save()
        rect = option.rect
        painter.setPen(QPen(QColor(tokens.get("border", "#e2e7ee")), 1))
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
        if (option.state & QStyle.StateFlag.State_Selected and widget is not None
                and index.column() == self._first_visible_logical(widget)):
            painter.fillRect(rect.left(), rect.top(), SELECTION_BAR_WIDTH,
                             rect.height(), QColor(tokens.get("accent", "#2563eb")))
        painter.restore()

    def _paint_badge(self, painter, option, index, cdef, tokens, fmt=None):
        data = index.data(BADGE_ROLE)
        if not data:
            return
        text, role = data
        bg = tokens.get(f"badge_{role}_bg") if role else None
        fg = tokens.get(f"badge_{role}_text") if role else None
        if fmt and fmt.foreground:
            fg = fmt.foreground
        rect = option.rect
        fm = QFontMetrics(option.font)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(option.font)
        left = rect.left() + 8
        if bg is None:
            # Unknown label: plain text.
            painter.setPen(QColor(fg or tokens.get("text", "#1d2230")))
            painter.drawText(rect.adjusted(8, 0, -8, 0),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                             _elide(fm, text, rect.width() - 16))
            painter.restore()
            return
        avail = rect.width() - 16
        width = min(fm.horizontalAdvance(text) + 2 * BADGE_PADDING, avail)
        pill = QRectF(left, rect.top() + (rect.height() - BADGE_HEIGHT) / 2.0,
                      width, BADGE_HEIGHT)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(bg))
        painter.drawRoundedRect(pill, BADGE_HEIGHT / 2.0, BADGE_HEIGHT / 2.0)
        painter.setPen(QColor(fg))
        painter.drawText(pill.adjusted(BADGE_PADDING, 0, -BADGE_PADDING, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         _elide(fm, text, int(width - 2 * BADGE_PADDING)))
        painter.restore()

    # ---- checkbox interaction ------------------------------------------------
    def editorEvent(self, event, model, option, index):
        cdef = self._model_column(index)
        if cdef is None or index.model() is not model:
            return False
        if cdef.type == "checkbox":
            if not (index.flags() & Qt.ItemFlag.ItemIsUserCheckable):
                return False
            etype = event.type()
            toggle = False
            if etype == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                toggle = self.check_rect(option.rect).adjusted(-4, -4, 4, 4).contains(
                    event.position())
            elif etype == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Select):
                toggle = True
            if toggle:
                current = index.data(Qt.ItemDataRole.CheckStateRole)
                new = (Qt.CheckState.Unchecked if current == Qt.CheckState.Checked
                       else Qt.CheckState.Checked)
                return model.setData(index, new.value, Qt.ItemDataRole.CheckStateRole)
            return False
        return super().editorEvent(event, model, option, index)

    # ---- editors ------------------------------------------------------------------
    def createEditor(self, parent, option, index):
        cdef = self._model_column(index)
        if cdef is None or not index.flags() & Qt.ItemFlag.ItemIsEditable:
            return None
        ctype = cdef.type
        if ctype in ("date", "datetime"):
            editor = QDateEdit(parent)
            editor.setCalendarPopup(True)
            editor.setDisplayFormat("dd/MM/yyyy")
            return editor
        if ctype == "number":
            editor = QLineEdit(parent)
            editor.setAlignment(Qt.AlignmentFlag.AlignRight)
            return editor
        if ctype == "combo":
            editor = QComboBox(parent)
            editor.addItems(cdef.items)
            editor.setEditable(True)
            return editor
        return super().createEditor(parent, option, index)

    def updateEditorGeometry(self, editor, option, index):
        # The text rectangle excludes the horizontal padding of the cell.
        editor.setGeometry(option.rect)

    def setEditorData(self, editor, index):
        if isinstance(editor, QDateEdit):
            value = index.data(Qt.ItemDataRole.EditRole)
            if hasattr(value, "year"):
                editor.setDate(QDate(value.year, value.month, value.day))
            else:
                editor.setDate(QDate.currentDate())
        elif isinstance(editor, QLineEdit):
            editor.setText(str(index.data(Qt.ItemDataRole.EditRole) or ""))
        elif isinstance(editor, QComboBox):
            text = str(index.data(Qt.ItemDataRole.EditRole) or "")
            i = editor.findText(text)
            if i >= 0:
                editor.setCurrentIndex(i)
            else:
                editor.setCurrentText(text)
        else:
            super().setEditorData(editor, index)

    def setModelData(self, editor, model, index):
        if isinstance(editor, QDateEdit):
            d = editor.date()
            model.setData(index, date(d.year(), d.month(), d.day()))
        elif isinstance(editor, QLineEdit):
            column = self._model_column(index)
            raw = editor.text()
            model.setData(index, raw if column and (column.preserve_display or column.value_parser)
                          else raw.strip())
        elif isinstance(editor, QComboBox):
            model.setData(index, editor.currentText())
        else:
            super().setModelData(editor, model, index)
