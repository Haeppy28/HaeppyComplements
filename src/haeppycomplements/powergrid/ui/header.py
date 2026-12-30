"""PowerHeader: two-tier horizontal header with the filter editors inside.

The header is ``TITLE_HEIGHT`` px of titles plus (when filters are visible)
``FILTER_HEIGHT`` px of filter editors.  The editors are children of the
header's viewport positioned from ``sectionViewportPosition`` /
``sectionSize``, so they follow resizing, moving, hiding and scrolling.
The options button sits at the right end of the title tier and never scrolls.
"""

import logging
from typing import Callable, Dict, List, Optional

from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, QSize, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QHeaderView, QLineEdit, QToolButton,
)

from ..core.column_def import ColumnDef
from ..core.filters import OPERATOR_LABELS, OPERATOR_SYMBOLS
from .icons import chevron_icon, draw_checkbox, draw_sort_arrow
from .operator_menu import OperatorMenu

log = logging.getLogger("haeppycomplements.powergrid")

TITLE_HEIGHT = 32
FILTER_HEIGHT = 34
EDITOR_MARGIN = 4
OPTIONS_SIZE = 24
OPTIONS_MARGIN = 5
CHECK_BOX = 14

CHECK_FILTER_ITEMS = ("Todos", "Marcado", "Desmarcado")


def _repolish(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


class FilterEditor(QFrame):
    """Filter box of one column: operator button + text box (or a combo).

    ``changed(col)`` fires on typing (the grid debounces it); ``applied(col)``
    fires when the filter must be applied immediately (operator change, Enter,
    checkbox combo).
    """

    changed = Signal(int)
    applied = Signal(int)

    def __init__(self, logical: int, cdef: ColumnDef, parent=None):
        super().__init__(parent)
        self.logical = logical
        self.cdef = cdef
        self._operator = cdef.filter_operator
        self._block = False
        self._menu: Optional[OperatorMenu] = None
        self.setObjectName("PowerGridFilterBox")
        self.setProperty("active", False)
        self.setProperty("invalid", False)
        self.setProperty("focused", False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.op_button: Optional[QToolButton] = None
        self.edit: Optional[QLineEdit] = None
        self.combo: Optional[QComboBox] = None

        if cdef.type == "checkbox":
            self.combo = QComboBox(self)
            self.combo.setObjectName("PowerGridFilterCombo")
            self.combo.addItems(CHECK_FILTER_ITEMS)
            self.combo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.combo.currentIndexChanged.connect(self._on_combo)
            layout.addWidget(self.combo)
        else:
            self.op_button = QToolButton(self)
            self.op_button.setObjectName("PowerGridOperatorButton")
            self.op_button.setFixedWidth(26)
            self.op_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.op_button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.op_button.clicked.connect(self.show_operator_menu)
            layout.addWidget(self.op_button)
            from .filter_controls import FilterInput
            self.edit = FilterInput(self)
            self.edit.setObjectName("PowerGridFilterEdit")
            self.edit.setPlaceholderText("Filtrar…")
            self.edit.textChanged.connect(self._on_text_changed)
            self.edit.returnPressed.connect(self._submit)
            self.edit.installEventFilter(self)
            layout.addWidget(self.edit, 1)
            self._update_operator_button()

    # -- state -------------------------------------------------------------
    def _submit(self):
        self.applied.emit(self.logical)

    def operator(self) -> str:
        return self._operator

    def text(self) -> str:
        return self.edit.text() if self.edit is not None else ""

    def set_operator(self, code: str):
        self._operator = code
        self._update_operator_button()

    def set_text(self, text: str):
        if self.edit is None:
            return
        self._block = True
        try:
            self.edit.setText(text)
        finally:
            self._block = False
        self._refresh_active()

    def check_state(self) -> Optional[bool]:
        """Checkbox filter: None (Todos), True (Marcado) or False (Desmarcado)."""
        if self.combo is None:
            return None
        return {0: None, 1: True, 2: False}[self.combo.currentIndex()]

    def set_check_state(self, state: Optional[bool]):
        if self.combo is None:
            return
        self._block = True
        try:
            self.combo.setCurrentIndex(0 if state is None else (1 if state else 2))
        finally:
            self._block = False
        self._refresh_active()

    def clear(self):
        if self.edit is not None:
            self.set_text("")
        if self.combo is not None:
            self.set_check_state(None)
        self.set_invalid(False)

    def is_empty(self) -> bool:
        if self.combo is not None:
            return self.combo.currentIndex() == 0
        return not self.text().strip()

    def set_invalid(self, invalid: bool, tip: str = ""):
        if bool(self.property("invalid")) != invalid:
            self.setProperty("invalid", invalid)
            _repolish(self)
        self.setToolTip(tip if invalid else "")

    def _refresh_active(self):
        active = not self.is_empty()
        if bool(self.property("active")) != active:
            self.setProperty("active", active)
            _repolish(self)
            if self.combo is not None:
                self.combo.setProperty("active", active)
                _repolish(self.combo)

    def _update_operator_button(self):
        if self.op_button is not None:
            self.op_button.setText(OPERATOR_SYMBOLS.get(self._operator, "≈"))
            self.op_button.setToolTip(OPERATOR_LABELS.get(self._operator, ""))

    # -- events --------------------------------------------------------------
    def _on_text_changed(self, _text):
        self._refresh_active()
        if not self._block:
            self.changed.emit(self.logical)

    def _on_combo(self, _index):
        self._refresh_active()
        if not self._block:
            self.applied.emit(self.logical)

    def eventFilter(self, obj, event):
        if obj is self.edit:
            if event.type() == QEvent.Type.FocusIn:
                self.setProperty("focused", True)
                _repolish(self)
            elif event.type() == QEvent.Type.FocusOut:
                self.setProperty("focused", False)
                _repolish(self)
        return super().eventFilter(obj, event)

    def build_operator_menu(self) -> OperatorMenu:
        menu = OperatorMenu(self._operator, self)
        menu.operatorSelected.connect(self._on_operator_selected)
        return menu

    def show_operator_menu(self):
        if self.op_button is None:
            return
        self._menu = self.build_operator_menu()
        self._menu.popup(self.op_button.mapToGlobal(QPoint(0, self.op_button.height() + 2)))

    def _on_operator_selected(self, code: str):
        self.set_operator(code)
        self.applied.emit(self.logical)


class PowerHeader(QHeaderView):
    """Two-tier header: titles (with sort arrow) and filter editors."""

    sortRequested = Signal(int)              # logical column clicked
    contextRequested = Signal(int, QPoint)   # logical column, global position
    filterChanged = Signal(int)              # typing (debounce in the grid)
    filterApplied = Signal(int)              # apply immediately
    optionsClicked = Signal()
    checkAllRequested = Signal(int)          # header checkbox of a checkbox column
    headerHeightChanged = Signal()

    def __init__(self, columns: List[ColumnDef], parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._columns = columns
        self._tokens: Dict[str, str] = {}
        self._editors: Dict[int, FilterEditor] = {}
        self._filters_visible = True
        self._frozen = set()
        self._sort_col = -1
        self._sort_desc = False
        self._swallow_release = False
        self._pressed = False
        self._check_state_getter: Callable[[int], object] = lambda col: Qt.CheckState.Unchecked

        self.setSectionsMovable(True)
        self.setSectionsClickable(True)
        self.setHighlightSections(False)
        self.setStretchLastSection(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)
        self.sectionClicked.connect(self.sortRequested)

        self.options_button = QToolButton(self.viewport())
        self.options_button.setObjectName("PowerGridOptionsButton")
        self.options_button.setFixedSize(OPTIONS_SIZE, OPTIONS_SIZE)
        self.options_button.setToolTip("Opciones de la tabla")
        self.options_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.options_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.options_button.clicked.connect(self.optionsClicked)

        self.sectionResized.connect(self._layout_editors)
        self.sectionMoved.connect(self._layout_editors)
        self.geometriesChanged.connect(self._layout_editors)
        self.sectionCountChanged.connect(self._layout_editors)

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------
    def set_tokens(self, tokens: Dict[str, str]):
        self._tokens = dict(tokens)
        self.options_button.setIcon(chevron_icon(tokens.get("accent_text", "#ffffff")))
        self.viewport().update()

    def set_check_state_getter(self, getter: Callable[[int], object]):
        self._check_state_getter = getter

    def build_editors(self):
        """Create one filter editor per column that allows filtering."""
        for ed in self._editors.values():
            ed.deleteLater()
        self._editors = {}
        for logical, cdef in enumerate(self._columns):
            if not cdef.filter:
                continue
            ed = FilterEditor(logical, cdef, self.viewport())
            ed.changed.connect(self.filterChanged)
            ed.applied.connect(self.filterApplied)
            self._editors[logical] = ed
        self.options_button.raise_()
        self._layout_editors()

    def editor(self, logical: int) -> Optional[FilterEditor]:
        return self._editors.get(logical)

    def editors(self) -> Dict[int, FilterEditor]:
        return self._editors

    # ------------------------------------------------------------------
    # Height / tiers
    # ------------------------------------------------------------------
    def filters_visible(self) -> bool:
        return self._filters_visible

    def set_filters_visible(self, visible: bool):
        visible = bool(visible)
        if visible == self._filters_visible:
            return
        self._filters_visible = visible
        self.updateGeometry()
        self.headerHeightChanged.emit()
        self._layout_editors()
        self.viewport().update()

    def header_height(self) -> int:
        return TITLE_HEIGHT + (FILTER_HEIGHT if self._filters_visible else 0)

    def sizeHint(self):
        base = super().sizeHint()
        return QSize(base.width(), self.header_height())

    # ------------------------------------------------------------------
    # Sort indicator (drawn by this header, not by Qt)
    # ------------------------------------------------------------------
    def set_sort(self, col: int, descending: bool = False):
        self._sort_col = col
        self._sort_desc = descending
        self.viewport().update()

    # ------------------------------------------------------------------
    # Layout of editors and options button
    # ------------------------------------------------------------------
    def band_columns(self, keys, origin, edge):
        """Yield the clipped geometry of the two zones in visual order."""
        end = origin + self.viewport().width()
        for visual in range(self.count()):
            col = self.logicalIndex(visual)
            if self.isSectionHidden(col):
                continue
            pinned = col in self._frozen
            x = self.sectionPosition(col) if pinned else origin + self.sectionViewportPosition(col)
            left = max(x, 0 if pinned else origin + edge)
            right = min(x + self.sectionSize(col), edge if pinned else end)
            if right > left:
                yield keys[col], pinned, left, right

    def filter_anchor(self, col):
        x = self.sectionPosition(col) if col in self._frozen else self.sectionViewportPosition(col)
        return self.mapToGlobal(QPoint(x, self.height()))

    def set_frozen_header(self, header, frozen):
        self._frozen = set(frozen)
        for col, editor in self._editors.items():
            parent = (header if col in self._frozen else self).viewport()
            if editor.parentWidget() is not parent:
                editor.setParent(parent)
        self._layout_editors()

    @Slot()
    def _layout_editors(self, *_args):
        for logical, ed in self._editors.items():
            if self.isSectionHidden(logical) or not self._filters_visible:
                ed.hide()
                continue
            x = self.sectionPosition(logical) if logical in self._frozen else self.sectionViewportPosition(logical)
            w = self.sectionSize(logical) - 2 * EDITOR_MARGIN
            if w < 24:
                ed.hide()
                continue
            ed.setGeometry(x + EDITOR_MARGIN, TITLE_HEIGHT + EDITOR_MARGIN,
                           w, FILTER_HEIGHT - 2 * EDITOR_MARGIN)
            ed.show()
        self.options_button.move(
            max(0, self.viewport().width() - OPTIONS_SIZE - OPTIONS_MARGIN),
            (TITLE_HEIGHT - OPTIONS_SIZE) // 2)
        self.options_button.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout_editors()

    @Slot()
    def relayout(self, *_args):
        """Reposition editors and options button (call after horizontal scroll)."""
        self._layout_editors()

    def showEvent(self, event):
        super().showEvent(event)
        self._layout_editors()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------
    def _last_visible_logical(self) -> int:
        for visual in range(self.count() - 1, -1, -1):
            logical = self.logicalIndex(visual)
            if not self.isSectionHidden(logical):
                return logical
        return -1

    def _check_rect(self, section_rect: QRect) -> QRect:
        return QRect(section_rect.left() + 8,
                     section_rect.top() + (TITLE_HEIGHT - CHECK_BOX) // 2,
                     CHECK_BOX, CHECK_BOX)

    def bind_filters(self, grid):
        from weakref import ref
        self._filter_grid = ref(grid)
        grid.filtersChanged.connect(self.viewport().update)

    def _menu_rect(self, rect, col):
        x = rect.right() - 28
        if col == self._last_visible_logical() and not self.options_button.isHidden():
            x -= OPTIONS_SIZE + OPTIONS_MARGIN
        return QRect(x, rect.top()+4, 23, TITLE_HEIGHT-8)

    def paintSection(self, painter, rect, logicalIndex):
        if not rect.isValid():
            return
        t = self._tokens
        painter.save()
        painter.fillRect(rect, QColor(t.get("header_bg", "#f1f5f9")))
        if self._filters_visible:
            painter.fillRect(QRect(rect.left(), rect.top() + TITLE_HEIGHT,
                                   rect.width(), rect.height() - TITLE_HEIGHT),
                             QColor(t.get("filter_bg", "#fafbfc")))
        painter.setPen(QPen(QColor(t.get("border", "#e2e7ee")), 1))
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())

        cdef = self._columns[logicalIndex] if 0 <= logicalIndex < len(self._columns) else None
        title = str(self.model().headerData(logicalIndex, Qt.Orientation.Horizontal) or "")
        title_rect = QRect(rect.left() + 8, rect.top(), rect.width() - 16, TITLE_HEIGHT)

        if cdef is not None and cdef.type == "checkbox" and cdef.checkable:
            box = self._check_rect(rect)
            draw_checkbox(painter, QRectF(box), self._check_state_getter(logicalIndex), t)
            title_rect.setLeft(box.right() + 7)
        if logicalIndex == self._last_visible_logical():
            title_rect.setRight(title_rect.right() - (OPTIONS_SIZE + OPTIONS_MARGIN))
        if hasattr(self, "_filter_grid"):
            from .icons import line_icon
            box = self._menu_rect(rect, logicalIndex)
            if box.left() >= title_rect.left():
                title_rect.setRight(box.left()-2)
                grid = self._filter_grid()
                active = grid is not None and grid._has_value_filter(logicalIndex)
                if active:
                    painter.setRenderHint(painter.RenderHint.Antialiasing)
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor("#d8e8ff"))
                    painter.drawRoundedRect(QRectF(box),5,5)
                line_icon("filter" if active else "chev", "#2563eb" if active else t.get("header_indicator","#607590" if QColor(t["header_bg"]).lightness()>128 else "#cfddf1"),16).paint(painter,box.adjusted(3,3,-3,-3))
        sorted_here = logicalIndex == self._sort_col
        arrow_w = 15 if sorted_here else 0

        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        fm = QFontMetrics(font)
        avail = max(0, title_rect.width() - arrow_w)
        text = fm.elidedText(title, Qt.TextElideMode.ElideRight, avail)
        painter.setPen(QColor(t.get("header_text", "#0f172a")))
        painter.drawText(title_rect.adjusted(0, 0, -arrow_w, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        if sorted_here and avail > 0:
            x = title_rect.left() + fm.horizontalAdvance(text) + 6
            draw_sort_arrow(painter, x, rect.top() + TITLE_HEIGHT / 2.0, self._sort_desc,
                            QColor(t.get("accent", "#2563eb")))
        painter.restore()

    # ------------------------------------------------------------------
    # Mouse handling
    # ------------------------------------------------------------------
    def _near_boundary(self, pos: QPoint) -> bool:
        return self.logicalIndexAt(pos.x() - 4) != self.logicalIndexAt(pos.x() + 4)

    def user_dragging(self) -> bool:
        """True while a mouse button is held on the header (user resize/move)."""
        return self._pressed

    def mousePressEvent(self, event):
        self._swallow_release = False
        self._pressed = True
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            logical = self.logicalIndexAt(pos)
            if logical >= 0 and not self._near_boundary(pos):
                rect = QRect(self.sectionViewportPosition(logical), 0, self.sectionSize(logical), TITLE_HEIGHT)
                if self._menu_rect(rect, logical).contains(pos) and not self._check_rect(rect).contains(pos):
                    self._swallow_release = True
                    self.contextRequested.emit(logical, self.viewport().mapToGlobal(rect.bottomLeft()))
                    event.accept()
                    return
            if self._filters_visible and pos.y() >= TITLE_HEIGHT and not self._near_boundary(pos):
                # Empty part of the filter tier: not a title click.
                self._swallow_release = True
                event.accept()
                return
            cdef = self._columns[logical] if 0 <= logical < len(self._columns) else None
            if (cdef is not None and cdef.type == "checkbox" and cdef.checkable
                    and not self._near_boundary(pos)):
                section_rect = QRect(self.sectionViewportPosition(logical), 0,
                                     self.sectionSize(logical), self.header_height())
                if self._check_rect(section_rect).adjusted(-3, -3, 3, 3).contains(pos):
                    self._swallow_release = True
                    self.checkAllRequested.emit(logical)
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._pressed = False
        if self._swallow_release:
            self._swallow_release = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    @Slot(QPoint)
    def _on_context_menu(self, pos: QPoint):
        logical = self.logicalIndexAt(pos)
        if logical >= 0:
            self.contextRequested.emit(logical, self.mapToGlobal(pos))
