"""SummaryBar: one clickable cell under every column, aligned with the header."""

from typing import Callable, Dict, Optional

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QRegion, QAction, QActionGroup
from PySide6.QtWidgets import QFrame, QLabel, QMenu, QWidget

from ..features.summaries import (
    MENU_LABELS, NUMBERS_ONLY_HINT, allowed_ops, format_cell_html,
)

BAR_HEIGHT = 34


class SummaryCell(QLabel):
    """Label that reports clicks and can be flagged ``active``."""

    clicked = Signal(int)

    def __init__(self, logical: int, parent: QWidget):
        super().__init__(parent)
        self.logical = logical
        self.setObjectName("PowerGridSummaryCell")
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setProperty("active", False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

    def set_active(self, active: bool):
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.logical)
            event.accept()
        else:
            super().mousePressEvent(event)


class SummaryBar(QFrame):
    """Bar (height 34) whose cells follow the header sections."""

    cellClicked = Signal(int)

    def __init__(self, column_count: int, parent=None):
        super().__init__(parent)
        self.setObjectName("PowerGridSummaryBar")
        self.setFixedHeight(BAR_HEIGHT)
        self._inner = QWidget(self)
        self._inner.setObjectName("PowerGridSummaryInner")
        self.cells: Dict[int, SummaryCell] = {}
        for logical in range(column_count):
            cell = SummaryCell(logical, self._inner)
            cell.clicked.connect(self.cellClicked.emit)
            self.cells[logical] = cell

    def set_scope(self, config):
        text = ""
        if config.mode != "none":
            text = ("Total filtrado" if config.summary_scope == "filtered" else
                    "Página actual" if config.mode == "paged" else "Filas cargadas")
        self.setToolTip(text)

    def set_cell(self, logical: int, op: Optional[str], value: str):
        self.cells[logical].setText(format_cell_html(op, value))

    def cell_text(self, logical: int) -> str:
        return self.cells[logical].text()

    def relayout(self, header, viewport: QWidget, frozen=()):
        """Align the cells under the header sections of ``viewport``'s table."""
        origin = self.mapFromGlobal(viewport.mapToGlobal(QPoint(0, 0))).x()
        if frozen:
            origin = 0
        self._inner.setGeometry(origin, 0, viewport.width() + (2 if frozen else 0), self.height())
        # Walk the columns in visual order. A cell with text may run over the
        # following empty cells (like a spreadsheet), so "Recuento 2 de 5" is not
        # clipped under a narrow column.
        visible = [header.logicalIndex(v) for v in range(header.count())
                   if not header.isSectionHidden(header.logicalIndex(v))]
        for logical, cell in self.cells.items():
            if logical not in visible:
                cell.hide()
        edge = sum(header.sectionSize(c) for c in frozen)
        for i, logical in enumerate(visible):
            cell = self.cells[logical]
            width = header.sectionSize(logical)
            if cell.text():
                for nxt in visible[i + 1:]:
                    if self.cells[nxt].text() or (logical in frozen and nxt not in frozen):
                        break
                    width += header.sectionSize(nxt)
            x = (header.sectionPosition(logical) if logical in frozen
                 else header.sectionViewportPosition(logical) + (2 if frozen else 0))
            cell.setGeometry(x, 0, width, self.height())
            cell.clearMask()
            if edge and logical not in frozen and x < edge:
                if x + width <= edge:
                    cell.hide()
                    continue
                cell.setMask(QRegion(edge - x, 0, width, self.height()))
            cell.show()
            if cell.text():
                cell.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.updateGeometry()


def build_summary_menu(parent: QWidget, title: str, col_type: str,
                       current: Optional[str],
                       on_pick: Callable[[Optional[str]], None]) -> QMenu:
    """Menu "Resumen · <title>" with the operations allowed for ``col_type``."""
    menu = QMenu(parent)
    header = QAction(f"Resumen · {title}", menu)
    header.setEnabled(False)
    menu.addAction(header)
    menu.addSeparator()
    group = QActionGroup(menu)
    group.setExclusive(True)
    entries = [("Ninguno", None)] + [(MENU_LABELS[op], op) for op in allowed_ops(col_type)]
    menu.summary_actions = {}
    for label, op in entries:
        action = QAction(label, menu)
        action.setCheckable(True)
        action.setChecked(op == current)
        action.setData(op)
        group.addAction(action)
        menu.addAction(action)
        menu.summary_actions[op] = action
    group.triggered.connect(lambda act: on_pick(act.data()))
    if col_type not in ("number", "checkbox"):
        menu.addSeparator()
        hint = QAction(NUMBERS_ONLY_HINT, menu)
        hint.setEnabled(False)
        menu.addAction(hint)
    return menu
