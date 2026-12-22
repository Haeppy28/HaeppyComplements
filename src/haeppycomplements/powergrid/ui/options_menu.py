"""Options menu of the corner button and the "Columnas" panel."""

import importlib.util
from typing import Callable, Dict, Optional

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from .icons import draw_checkbox, svg_icon

MAX_PANEL_ROWS = 15
FIXED_SUFFIX = " · fija"
COLUMNS_HINT = "Arrastra un encabezado para cambiar el orden."


def openpyxl_available() -> bool:
    return importlib.util.find_spec("openpyxl") is not None


def build_options_menu(grid, parent: Optional[QWidget] = None) -> QMenu:
    """Menu of the ▾ button for ``grid`` (a PowerGrid)."""
    menu = QMenu(parent or grid)
    menu.setObjectName("PowerGridOptionsMenu")
    tokens = grid.tokens()
    color = tokens.get("muted", "#677083")

    menu.addAction(svg_icon("clipboard.svg", color), "Copiar la tabla al portapapeles",
                   lambda: grid.copy_table())
    export = menu.addAction(svg_icon("excel.svg", color), "Exportar tabla a Excel",
                            grid._export_menu)
    if not openpyxl_available():
        export.setEnabled(False)
        export.setToolTip("Instala openpyxl para exportar")
        menu.setToolTipsVisible(True)
    if grid._excel_job is not None:
        export.setEnabled(False)
    from .excel_menu import add_excel_menu
    add_excel_menu(grid, menu, export)
    menu.addAction(svg_icon("filter_funnel.svg", color),
                   "Ocultar filtros" if grid.filters_visible() else "Mostrar filtros",
                   lambda: grid.set_filters_visible(not grid.filters_visible()))
    if grid.summary_enabled():
        menu.addAction("Ocultar resumen" if grid.summary_visible() else "Mostrar resumen",
                       lambda: grid.set_summary_visible(not grid.summary_visible()))
    clear = menu.addAction(svg_icon("sort_clear.svg", color), "Quitar todos los filtros",
                           lambda: grid.clear_filters())
    clear.setEnabled(grid.has_filters())
    if grid.get_paging().mode != "none":
        menu.addAction("Recargar datos", lambda: grid.reload_data())
        if grid.summary_enabled():
            scope = grid.get_paging().summary_scope
            menu.addAction("Resumir filas cargadas" if scope == "filtered" else "Resumir total filtrado",
                           lambda: grid.set_summary_scope("current" if scope == "filtered" else "filtered"))
    menu.addSeparator()
    visible, total = grid.column_counts()
    menu.addAction(f"Columnas ({visible}/{total})  ›", lambda: grid.show_columns_panel())
    return menu


class _PanelCheckBox(QCheckBox):
    """Check box painted with the theme tokens (no image files needed)."""

    def __init__(self, text: str, tokens_getter: Callable[[], Dict[str, str]], parent=None):
        super().__init__(text, parent)
        self._tokens = tokens_getter
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def sizeHint(self):
        width = self.fontMetrics().horizontalAdvance(self.text()) + 38
        return QSize(width, 28)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        box = QRectF(6, (self.height() - 16) / 2.0, 16, 16)
        state = Qt.CheckState.Checked if self.isChecked() else Qt.CheckState.Unchecked
        draw_checkbox(painter, box, state, self._tokens(), self.isEnabled())
        group = QPalette.ColorGroup.Normal if self.isEnabled() else QPalette.ColorGroup.Disabled
        painter.setPen(self.palette().color(group, QPalette.ColorRole.WindowText))
        painter.drawText(self.rect().adjusted(30, 0, 0, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         self.text())
        painter.end()


class ColumnsPanel(QFrame):
    """Popup that replaces the options menu: show/hide columns.

    Layout: back button, "Mostrar todas" / "Restablecer" links, one check box
    per column in the current visual order, footer hint.  Toggling applies
    immediately and the panel stays open.
    """

    backRequested = Signal()

    def __init__(self, grid, parent: Optional[QWidget] = None):
        super().__init__(parent or grid, Qt.WindowType.Popup)
        self.setObjectName("PowerGridColumnsPanel")
        self._grid = grid
        self.checkboxes: Dict[str, QCheckBox] = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(4)

        self.back_button = QPushButton("‹  Columnas")
        self.back_button.setObjectName("PowerGridPanelBack")
        self.back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_button.clicked.connect(self._on_back)
        outer.addWidget(self.back_button)

        links = QHBoxLayout()
        links.setContentsMargins(0, 0, 0, 0)
        links.addStretch(1)
        self.show_all_button = QPushButton("Mostrar todas")
        self.reset_button = QPushButton("Restablecer")
        for b in (self.show_all_button, self.reset_button):
            b.setObjectName("PowerGridPanelLink")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            links.addWidget(b)
        outer.addLayout(links)
        self.show_all_button.clicked.connect(self._on_show_all)
        self.reset_button.clicked.connect(self._on_reset)

        body = QWidget()
        body.setObjectName("PowerGridPanelList")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        order = grid.visual_order()
        for key in order:
            cdef = grid.column_def(key)
            fixed = not cdef.hideable
            cb = _PanelCheckBox(cdef.title + (FIXED_SUFFIX if fixed else ""), grid.tokens)
            cb.setChecked(grid.column_visible(key))
            cb.setEnabled(not fixed)
            cb.toggled.connect(lambda checked, k=key: self._grid.set_column_visible(k, checked))
            self.checkboxes[key] = cb
            body_layout.addWidget(cb)
        if len(order) > MAX_PANEL_ROWS:
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.Shape.NoFrame)
            area.setWidget(body)
            area.setFixedHeight(MAX_PANEL_ROWS * 26 + 4)
            outer.addWidget(area)
        else:
            outer.addWidget(body)

        sep = QFrame()
        sep.setObjectName("PowerGridPanelSeparator")
        sep.setFixedHeight(1)
        outer.addWidget(sep)
        hint = QLabel(COLUMNS_HINT)
        hint.setObjectName("PowerGridPanelHint")
        hint.setWordWrap(True)
        outer.addWidget(hint)
        self.setMinimumWidth(240)

    def _on_back(self):
        self.close()
        self.backRequested.emit()

    def _on_show_all(self):
        self._grid.show_all_columns()
        self._sync()

    def _on_reset(self):
        self._grid.reset_columns()
        self._sync()

    def _sync(self):
        for key, cb in self.checkboxes.items():
            cb.blockSignals(True)
            cb.setChecked(self._grid.column_visible(key))
            cb.blockSignals(False)
