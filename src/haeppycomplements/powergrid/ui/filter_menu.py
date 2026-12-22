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


def _iter_tree_leaves(item):
    """Iterate the leaf items (no children) of a QTreeWidgetItem."""
    for i in range(item.childCount()):
        child = item.child(i)
        if child.childCount():
            yield from _iter_tree_leaves(child)
        else:
            yield child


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

        header = QAction(f"Columna · {title}", self)
        header.setEnabled(False)
        self.addAction(header)
        self.addSeparator()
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


class ValueFilterMenu(QMenu):
    """Excel-style "filter by values" popup of one column.

    Search box, "Seleccionar todo / Ninguno / Quitar filtro", a list of check
    boxes (or a Year -> Month -> Date tree for ``date`` columns) and
    "Aplicar / Cancelar".  The result is combined with the other filters using
    AND.
    """

    valueFilterChanged = Signal(int, list)   # col, checked values (Aplicar)
    clearFilterRequested = Signal(int)       # col: remove the value filter

    def __init__(self, col, col_name, values, parent=None, selected_values=None,
                 col_type="text", date_format=None):
        super().__init__(parent)
        self.setObjectName("PowerGridValueMenu")
        self._col = col
        self._list = None
        self._tree = None
        self._col_type = col_type
        self._date_format = date_format or "dd/MM/yyyy"
        self._updating_tree = False
        # None = no filter (everything checked); a set (even empty) = current filter.
        self._selected = None if selected_values is None else set(str(v) for v in selected_values)
        self._all_values = list(values)

        title = QLabel(f"Filtrar por valores · {col_name}")
        title.setObjectName("PowerGridMenuTitle")
        title_action = QWidgetAction(self)
        title_action.setDefaultWidget(title)
        self.addAction(title_action)
        self.addSeparator()

        # The search box only decides WHICH values are shown.
        self._search = QLineEdit()
        self._search.setPlaceholderText("Buscar valor...")
        sa = QWidgetAction(self)
        sa.setDefaultWidget(self._search)
        self.addAction(sa)
        self._search.textChanged.connect(self._filter_values)

        toolbar = QWidget()
        tl = QHBoxLayout(toolbar)
        tl.setContentsMargins(8, 0, 8, 0)
        btn_all = QPushButton("Seleccionar todo")
        btn_all.clicked.connect(self._select_all)
        tl.addWidget(btn_all)
        btn_none = QPushButton("Ninguno")
        btn_none.clicked.connect(self._select_none)
        tl.addWidget(btn_none)
        self._btn_clear = QPushButton("Quitar filtro")
        self._btn_clear.clicked.connect(self._clear_filter)
        self._btn_clear.setEnabled(self._selected is not None)
        tl.addWidget(self._btn_clear)
        ta = QWidgetAction(self)
        ta.setDefaultWidget(toolbar)
        self.addAction(ta)

        if col_type == "date":
            self._tree = QTreeWidget()
            self._tree.setHeaderHidden(True)
            self._tree.setColumnCount(1)
            self._tree.setMinimumWidth(240)
            self._tree.setMaximumHeight(240)
            la = QWidgetAction(self)
            la.setDefaultWidget(self._tree)
            self.addAction(la)
            self._build_date_tree()
            self._tree.itemChanged.connect(self._on_tree_item_changed)
        else:
            self._list = QListWidget()
            self._list.setMinimumWidth(240)
            self._list.setMaximumHeight(220)
            la = QWidgetAction(self)
            la.setDefaultWidget(self._list)
            self.addAction(la)
            for v in self._all_values:
                item = QListWidgetItem(str(v))
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(
                    Qt.CheckState.Checked
                    if (self._selected is None or str(v) in self._selected)
                    else Qt.CheckState.Unchecked)
                self._list.addItem(item)

        apply_bar = QWidget()
        al = QHBoxLayout(apply_bar)
        al.setContentsMargins(8, 0, 8, 0)
        btn_apply = QPushButton("Aplicar")
        btn_apply.clicked.connect(self._apply_filter)
        al.addWidget(btn_apply)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.close)
        al.addWidget(btn_cancel)
        aa = QWidgetAction(self)
        aa.setDefaultWidget(apply_bar)
        self.addAction(aa)

    # ----------------------------------------------------------- actions
    def show_for_header(self, header, col):
        self.popup(header.filter_anchor(col))

    def _apply_filter(self):
        self.valueFilterChanged.emit(self._col, self._collect_selected())
        self.close()

    def _clear_filter(self):
        self.clearFilterRequested.emit(self._col)
        self.close()

    def _collect_selected(self):
        """Checked values (visible and hidden by the search)."""
        if self._tree is not None:
            return [leaf.text(0)
                    for leaf in _iter_tree_leaves(self._tree.invisibleRootItem())
                    if leaf.checkState(0) == Qt.CheckState.Checked]
        if self._list is not None:
            return [self._list.item(i).text()
                    for i in range(self._list.count())
                    if self._list.item(i).checkState() == Qt.CheckState.Checked]
        return []

    def _filter_values(self, text):
        if self._tree is not None:
            self._filter_tree(text)
        elif self._list is not None:
            text = text.lower()
            for i in range(self._list.count()):
                self._list.item(i).setHidden(text not in self._list.item(i).text().lower())

    def _filter_tree(self, text):
        """Search over the date tree: hides branches without matches."""
        text = text.lower()
        root = self._tree.invisibleRootItem()
        for i in range(root.childCount()):
            year_item = root.child(i)
            year_any = text in year_item.text(0).lower()
            for j in range(year_item.childCount()):
                month_item = year_item.child(j)
                month_any = text in month_item.text(0).lower()
                for k in range(month_item.childCount()):
                    date_item = month_item.child(k)
                    date_match = text in date_item.text(0).lower()
                    date_item.setHidden(not date_match)
                    month_any = month_any or date_match
                month_item.setHidden(not month_any)
                month_item.setExpanded(month_any and text != "")
                year_any = year_any or month_any
            year_item.setHidden(not year_any)
            year_item.setExpanded(year_any and text != "")

    def _select_all(self):
        """Check only the VISIBLE values (according to the search)."""
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Checked, only_visible=True)
        else:
            for i in range(self._list.count()):
                item = self._list.item(i)
                if not item.isHidden():
                    item.setCheckState(Qt.CheckState.Checked)

    def _select_none(self):
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Unchecked, only_visible=False)
        else:
            for i in range(self._list.count()):
                self._list.item(i).setCheckState(Qt.CheckState.Unchecked)

    # --------------------------------------------------- date tree
    def _build_date_tree(self):
        """Year -> Month -> Date tree from the available values."""
        selected = self._selected
        groups = {}      # year -> month -> [date_str]
        ungrouped = []   # values that are not dates
        for v in self._all_values:
            d = QDate.fromString(str(v), self._date_format)
            if d.isValid():
                groups.setdefault(d.year(), {}).setdefault(d.month(), []).append(str(v))
            else:
                ungrouped.append(str(v))

        root = self._tree.invisibleRootItem()
        for year in sorted(groups):
            yitem = QTreeWidgetItem([str(year)])
            yitem.setFlags(yitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(yitem)
            for month in sorted(groups[year]):
                mitem = QTreeWidgetItem([MONTH_NAMES[month - 1].capitalize()])
                mitem.setFlags(mitem.flags() | Qt.ItemFlag.ItemIsUserCheckable
                               | Qt.ItemFlag.ItemIsAutoTristate)
                yitem.addChild(mitem)
                for date_str in groups[year][month]:
                    ditem = QTreeWidgetItem([date_str])
                    ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    ditem.setCheckState(
                        0, Qt.CheckState.Checked
                        if (selected is None or date_str in selected)
                        else Qt.CheckState.Unchecked)
                    mitem.addChild(ditem)
        if ungrouped:
            oitem = QTreeWidgetItem(["Otros"])
            oitem.setFlags(oitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(oitem)
            for v in ungrouped:
                ditem = QTreeWidgetItem([v])
                ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                ditem.setCheckState(
                    0, Qt.CheckState.Checked
                    if (selected is None or v in selected) else Qt.CheckState.Unchecked)
                oitem.addChild(ditem)
        self._recompute_all()
        # Collapsed by default: only the years show, months and dates open on demand.
        self._tree.expandToDepth(0)

    def _aggregate_children(self, item):
        states = [item.child(i).checkState(0) for i in range(item.childCount())]
        if not states:
            return item.checkState(0)
        if all(s == Qt.CheckState.Checked for s in states):
            return Qt.CheckState.Checked
        if all(s == Qt.CheckState.Unchecked for s in states):
            return Qt.CheckState.Unchecked
        return Qt.CheckState.PartiallyChecked

    def _recompute_all(self):
        self._updating_tree = True
        try:
            def recompute(item):
                for i in range(item.childCount()):
                    recompute(item.child(i))
                if item.childCount():
                    item.setCheckState(0, self._aggregate_children(item))
            recompute(self._tree.invisibleRootItem())
        finally:
            self._updating_tree = False

    def _set_tree_leaves_state(self, state, only_visible=False):
        self._updating_tree = True
        try:
            for leaf in _iter_tree_leaves(self._tree.invisibleRootItem()):
                if only_visible and leaf.isHidden():
                    continue
                leaf.setCheckState(0, state)
        finally:
            self._updating_tree = False
        self._recompute_all()

    def _on_tree_item_changed(self, item, column):
        """Propagate checks up and down the hierarchy."""
        if self._updating_tree:
            return
        state = item.checkState(0)
        self._updating_tree = True
        try:
            if item.childCount() and state in (Qt.CheckState.Checked, Qt.CheckState.Unchecked):
                for i in range(item.childCount()):
                    child = item.child(i)
                    for j in range(child.childCount()):
                        child.child(j).setCheckState(0, state)
                    child.setCheckState(0, state)
            parent = item.parent()
            while parent is not None:
                parent.setCheckState(0, self._aggregate_children(parent))
                parent = parent.parent()
        finally:
            self._updating_tree = False
