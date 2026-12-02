"""GridDelegate: painting (badges, checkboxes, selection bar) and editors."""

from datetime import date
from typing import Callable, Dict

from PySide6.QtCore import QDate, QEvent, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QLineEdit, QStyle, QStyledItemDelegate,
    QStyleOptionViewItem,
)

from ..ui.icons import draw_checkbox
from .model import BADGE_ROLE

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

    def __init__(self, tokens_getter: Callable[[], Dict[str, str]], parent=None):
        super().__init__(parent)
        self._tokens = tokens_getter

    # ---- helpers --------------------------------------------------------
    def _model_column(self, index):
        model = index.model()
        source = model.sourceModel() if hasattr(model, "sourceModel") else model
        return source.get_column(index.column())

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
    def paint(self, painter, option, index):
        cdef = self._model_column(index)
        tokens = self._tokens()
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = option.widget
        style = widget.style() if widget is not None else None
        ctype = cdef.type if cdef is not None else "text"

        if ctype == "badge" or ctype == "checkbox":
            opt.text = ""
            opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
            if style is not None:
                style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
            if ctype == "badge":
                self._paint_badge(painter, option, index, cdef, tokens)
            else:
                state = index.data(Qt.ItemDataRole.CheckStateRole)
                enabled = bool(index.flags() & Qt.ItemFlag.ItemIsUserCheckable)
                draw_checkbox(painter, self.check_rect(option.rect), state, tokens, enabled)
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

    def _paint_badge(self, painter, option, index, cdef, tokens):
        data = index.data(BADGE_ROLE)
        if not data:
            return
        text, role = data
        bg = tokens.get(f"badge_{role}_bg") if role else None
        fg = tokens.get(f"badge_{role}_text") if role else None
        rect = option.rect
        fm = QFontMetrics(option.font)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(option.font)
        left = rect.left() + 8
        if bg is None:
            # Unknown label: plain text.
            painter.setPen(QColor(tokens.get("text", "#1d2230")))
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
        if cdef is not None and cdef.type == "checkbox":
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
        ctype = cdef.type if cdef is not None else "text"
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
            model.setData(index, editor.text().strip())
        elif isinstance(editor, QComboBox):
            model.setData(index, editor.currentText())
        else:
            super().setModelData(editor, model, index)
