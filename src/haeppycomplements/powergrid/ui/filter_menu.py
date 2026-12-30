"""Column menu (right click on a header) and the Excel-style value popup."""

from typing import Dict, Optional

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu,
    QPushButton, QTreeWidget, QTreeWidgetItem, QWidget, QWidgetAction,
)

from ..core.formatting import MONTH_NAMES
from .icons import svg_icon

EMPTY_LABEL = "(Vacías)"


from .value_filter_menu import ValueFilterMenu, _iter_tree_leaves


class ColumnMenu(QMenu):
    """Right-click menu of a header section.

    Signals carry the user's intent; ``PowerGrid`` connects them to its API.
    """

    sortRequested = Signal(object)        # "asc" | "desc" | None
    valueFilterRequested = Signal()
    clearFilterRequested = Signal()
    exportRequested = Signal()
    copyRequested = Signal()
    columnsRequested = Signal()

    def __init__(self, title: str, sort_order: Optional[str], has_filter: bool,
                 can_value_filter: bool = True, tokens: Optional[Dict[str, str]] = None,
                 parent=None):
        super().__init__(parent)
        self.setObjectName("PowerGridColumnMenu")
        icon_color = (tokens or {}).get("muted", "#677083")

        def icon(name):
            return svg_icon(name, icon_color)

        self.act_asc = self.addAction(icon("sort_up.svg"), "Ordenar ascendente")
        self.act_desc = self.addAction(icon("sort_down.svg"), "Ordenar descendente")
        self.act_clear_sort = self.addAction(icon("sort_clear.svg"), "Quitar orden")
        self.act_clear_sort.setEnabled(sort_order is not None)
        self.addSeparator()
        self.act_values = self.addAction(icon("filter_funnel.svg"), "Filtrar por valores…")
        self.act_values.setEnabled(can_value_filter)
        self.act_clear_filter = self.addAction(icon("sort_clear.svg"),
                                               "Quitar filtro de la columna")
        self.act_clear_filter.setEnabled(has_filter)
        self.addSeparator()
        self.act_export = self.addAction(icon("excel.svg"), "Exportar a Excel")
        self.act_copy = self.addAction(icon("clipboard.svg"), "Copiar al portapapeles")
        self.act_columns = self.addAction("Columnas…")

        self.act_asc.triggered.connect(lambda: self.sortRequested.emit("asc"))
        self.act_desc.triggered.connect(lambda: self.sortRequested.emit("desc"))
        self.act_clear_sort.triggered.connect(lambda: self.sortRequested.emit(None))
        self.act_values.triggered.connect(self.valueFilterRequested.emit)
        self.act_clear_filter.triggered.connect(self.clearFilterRequested.emit)
        from .options_menu import openpyxl_available
        self.act_export.setEnabled(openpyxl_available())
        self.act_export.triggered.connect(self.exportRequested.emit)
        self.act_copy.triggered.connect(self.copyRequested.emit)
        self.act_columns.triggered.connect(self.columnsRequested.emit)


    def add_freeze_actions(self, allowed, active):
        self.addSeparator()
        self.act_freeze = self.addAction("Congelar hasta esta columna")
        self.act_freeze.setEnabled(allowed)
        self.act_unfreeze = self.addAction("Descongelar columnas")
        self.act_unfreeze.setEnabled(active)
