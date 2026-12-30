"""FilterProxyModel: filtering and sorting of the grid, driven by caches.

``QSortFilterProxyModel`` calls back into Python for every row (once per row
for ``filterAcceptsRow`` and ``O(n log n)`` times for ``lessThan``), which is
too slow for tens of thousands of rows.  This proxy is a small flat
``QAbstractProxyModel`` that computes the visible/sorted list of source rows
with list comprehensions over the model's per-column caches and then swaps it
in with a single ``layoutChanged`` (persistent indexes, i.e. the current row
and the selection, are remapped).

Sorting is stable and empty values always go last, in both directions.
"""

from contextlib import contextmanager
from typing import Dict, Iterable, List, Optional, Set

from PySide6.QtCore import (
    QAbstractProxyModel, QModelIndex, QTimer, Qt, Signal,
)

from .value_formatter import ordered
from .filters import CompiledFilter, compile_filter


class FilterProxyModel(QAbstractProxyModel):
    """Flat proxy with typed text filters, value filters and cached sorting."""

    refreshed = Signal()   # emitted after the visible rows were recomputed

    def __init__(self, parent=None):
        super().__init__(parent)
        self.paging = None
        self._rows: List[int] = []
        self._inverse: Optional[Dict[int, int]] = None
        self._text_filters: Dict[int, CompiledFilter] = {}
        self._value_filters: Dict[int, Set[str]] = {}
        self._checkbox_filters: Dict[int, bool] = {}
        self._sort_col = -1
        self._sort_order = Qt.SortOrder.AscendingOrder
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self.refresh)
        self._batch_depth = 0
        self._batch_dirty = False

    # ------------------------------------------------------------------
    # Source model wiring
    # ------------------------------------------------------------------
    def setSourceModel(self, model):
        old = self.sourceModel()
        if old is not None:
            try:
                old.rowsInserted.disconnect(self._rows_inserted)
                old.modelReset.disconnect(self._on_source_reset)
                old.dataChanged.disconnect(self._on_source_data_changed)
            except (RuntimeError, TypeError):
                pass
        self.beginResetModel()
        super().setSourceModel(model)
        if model is not None:
            model.rowsInserted.connect(self._rows_inserted)
            model.modelReset.connect(self._on_source_reset)
            model.dataChanged.connect(self._on_source_data_changed)
        self._rows = self._compute_rows()
        self._inverse = None
        self.endResetModel()
        self.refreshed.emit()

    def _rows_inserted(self, parent, first, last):
        if self.paging and self.paging.external:
            self.beginInsertRows(QModelIndex(), first, last)
            self._rows.extend(range(first, last + 1))
            self._inverse = None
            self.endInsertRows()
            self.refreshed.emit()
        else:
            self.refresh()

    def _on_source_reset(self):
        self.beginResetModel()
        self._rows = self._compute_rows()
        self._inverse = None
        self.endResetModel()
        self.refreshed.emit()

    def _on_source_data_changed(self, top_left, bottom_right, roles=None):
        first, last = top_left.row(), bottom_right.row()
        c0, c1 = top_left.column(), bottom_right.column()
        if last - first > 50:
            if self._rows:
                self.dataChanged.emit(self.index(0, c0), self.index(len(self._rows) - 1, c1))
        else:
            inverse = self._inverse_map()
            for src in range(first, last + 1):
                prow = inverse.get(src)
                if prow is not None:
                    self.dataChanged.emit(self.index(prow, c0), self.index(prow, c1))
        affected = set(range(c0, c1 + 1))
        involved = (set(self._text_filters) | set(self._value_filters)
                    | set(self._checkbox_filters))
        if self._sort_col >= 0:
            involved.add(self._sort_col)
        if affected & involved and not self._refresh_timer.isActive():
            self._refresh_timer.start(0)
        else:
            self.refreshed.emit()

    # ------------------------------------------------------------------
    # QAbstractProxyModel interface
    # ------------------------------------------------------------------
    def index(self, row, column, parent=QModelIndex()):
        if parent.isValid() or not (0 <= row < len(self._rows)):
            return QModelIndex()
        model = self.sourceModel()
        if model is None or not (0 <= column < model.columnCount()):
            return QModelIndex()
        return self.createIndex(row, column)

    def parent(self, index):
        return QModelIndex()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        model = self.sourceModel()
        return 0 if parent.isValid() or model is None else model.columnCount()

    def mapToSource(self, proxy_index):
        model = self.sourceModel()
        if not proxy_index.isValid() or model is None:
            return QModelIndex()
        row = proxy_index.row()
        if not 0 <= row < len(self._rows):
            return QModelIndex()
        return model.index(self._rows[row], proxy_index.column())

    def mapFromSource(self, source_index):
        if not source_index.isValid():
            return QModelIndex()
        prow = self._inverse_map().get(source_index.row())
        if prow is None:
            return QModelIndex()
        return self.createIndex(prow, source_index.column())

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        model = self.sourceModel()
        if model is None or not index.isValid():
            return None
        row = self.source_row(index.row())
        if row < 0:
            return None
        return model.data(model.index(row, index.column()), role)

    def _inverse_map(self) -> Dict[int, int]:
        if self._inverse is None:
            self._inverse = {src: i for i, src in enumerate(self._rows)}
        return self._inverse

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def source_rows(self) -> List[int]:
        """Visible source rows in display order."""
        return list(self._rows)

    def source_row(self, proxy_row: int) -> int:
        return self._rows[proxy_row] if 0 <= proxy_row < len(self._rows) else -1

    def proxy_row(self, source_row: int) -> int:
        return self._inverse_map().get(source_row, -1)

    # -- filters ---------------------------------------------------------
    def set_text_filter(self, col: int, operator: str, text: str) -> CompiledFilter:
        """Set the typed text filter of ``col`` and refresh.

        Returns the compiled filter (check ``.invalid`` for a bad ``between``).
        """
        model = self.sourceModel()
        cdef = model.get_column(col) if model is not None else None
        if cdef and cdef.value_parser and cdef.type == "number":
            compiled = compile_filter(operator, text, cdef.type,
                                      parser=lambda value: model.parse_value(col, value))
        else:
            compiled = compile_filter(operator, text, cdef.type if cdef else "text")
        if compiled.active:
            self._text_filters[col] = compiled
        else:
            self._text_filters.pop(col, None)
        self.refresh()
        return compiled

    def get_text_filter(self, col: int) -> Optional[CompiledFilter]:
        return self._text_filters.get(col)

    def set_value_filter(self, col: int, values: Optional[Iterable[str]]):
        """Allowed display values of ``col`` (None removes the filter)."""
        if values is None:
            self._value_filters.pop(col, None)
        else:
            self._value_filters[col] = set(values)
        self.refresh()

    def get_value_filter(self, col: int) -> Optional[Set[str]]:
        return self._value_filters.get(col)

    def set_checkbox_filter(self, col: int, state: Optional[bool]):
        """None -> all rows, True -> only marked, False -> only unmarked."""
        if state is None:
            self._checkbox_filters.pop(col, None)
        else:
            self._checkbox_filters[col] = bool(state)
        self.refresh()

    def get_checkbox_filter(self, col: int) -> Optional[bool]:
        return self._checkbox_filters.get(col)

    def clear_all_filters(self):
        self._text_filters.clear()
        self._value_filters.clear()
        self._checkbox_filters.clear()
        self.refresh()

    def clear_column_filters(self, col: int):
        self._text_filters.pop(col, None)
        self._value_filters.pop(col, None)
        self._checkbox_filters.pop(col, None)
        self.refresh()

    def has_active_filters(self) -> bool:
        return bool(self._text_filters or self._value_filters or self._checkbox_filters)

    def column_has_filter(self, col: int) -> bool:
        return (col in self._text_filters or col in self._value_filters
                or col in self._checkbox_filters)

    # -- sorting -----------------------------------------------------------
    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        """Sort by ``column`` (-1 restores the source order)."""
        self._sort_col = column if column is not None and column >= 0 else -1
        self._sort_order = order
        self.refresh()

    def sortColumn(self) -> int:
        return self._sort_col

    def sortOrder(self):
        return self._sort_order

    # ------------------------------------------------------------------
    # Computation
    # ------------------------------------------------------------------
    def visible_source_rows(self, ignore_col: Optional[int] = None) -> List[int]:
        """Rows passing every filter (``ignore_col`` filters are skipped).

        Used by the value-filter popup to list the values still available,
        as Excel does.  The result is in source order (not sorted).
        """
        return self._filtered_rows(ignore_col)

    def _filtered_rows(self, ignore_col: Optional[int] = None) -> List[int]:
        model = self.sourceModel()
        if model is None:
            return []
        rows: Optional[List[int]] = None
        n = model.rowCount()
        for col, compiled in self._text_filters.items():
            if col == ignore_col:
                continue
            match = compiled.matcher(model.cache(col))
            rows = [r for r in (range(n) if rows is None else rows) if match(r)]
        for col, allowed in self._value_filters.items():
            if col == ignore_col:
                continue
            display = model.cache(col).display
            rows = [r for r in (range(n) if rows is None else rows)
                    if display[r] in allowed]
        for col, state in self._checkbox_filters.items():
            if col == ignore_col:
                continue
            marks = model.cache(col).sort
            if model.get_column(col).custom_values:
                marks = model.cache(col).parsed
            want = 1 if state else 0
            rows = [r for r in (range(n) if rows is None else rows) if marks[r] == want]
        return list(range(n)) if rows is None else rows

    def _compute_rows(self) -> List[int]:
        if self.paging is None:
            return self._ordered_rows()
        if self.paging.external:
            return list(range(self.sourceModel().rowCount()))
        rows = self.paging.all_rows if self.paging.navigating else self._ordered_rows()
        return self.paging.local_slice(rows)

    def _ordered_rows(self) -> List[int]:
        rows = self._filtered_rows()
        model = self.sourceModel()
        if model is None or self._sort_col < 0 or self._sort_col >= model.columnCount():
            return rows
        keys = model.cache(self._sort_col).sort
        present = [r for r in rows if keys[r] is not None]
        empty = [r for r in rows if keys[r] is None]
        # list.sort with reverse=True keeps equal keys in their original order.
        reverse = self._sort_order == Qt.SortOrder.DescendingOrder
        column = model.get_column(self._sort_col)
        if column.custom_values:
            present = ordered(present, keys.__getitem__, reverse, column.key, model.formattingError.emit)
        else:
            present.sort(key=keys.__getitem__, reverse=reverse)
        return present + empty

    @property
    def batching(self):
        return self._batch_depth > 0

    @contextmanager
    def batch_refresh(self):
        """Coalesce filter and sort changes into one layout update."""
        self._batch_depth += 1
        try:
            yield
        finally:
            self._batch_depth -= 1
            if not self._batch_depth and self._batch_dirty:
                self._batch_dirty = False
                self.refresh()

    def refresh(self):
        """Recompute the visible rows and swap them in keeping the selection."""
        if self._batch_depth:
            self._batch_dirty = True
            return
        new_rows = self._compute_rows()
        if new_rows != self._rows:
            self.layoutAboutToBeChanged.emit()
            old_persistent = self.persistentIndexList()
            old_pairs = [(self._rows[i.row()], i.column()) for i in old_persistent]
            self._rows = new_rows
            self._inverse = None
            if old_persistent:
                inverse = self._inverse_map()
                new_persistent = [
                    self.createIndex(inverse[src], col) if src in inverse else QModelIndex()
                    for src, col in old_pairs
                ]
                self.changePersistentIndexList(old_persistent, new_persistent)
            self.layoutChanged.emit()
        self.refreshed.emit()


def matching_values(proxy, col, empty_label, search_rows=None, remote=None):
    """Use original rows (including other filters) before applying pagination."""
    active = proxy.get_value_filter(col)
    if proxy.get_text_filter(col) is None:
        return None if active is None else {v or empty_label for v in active}
    if remote is not None:
        # A provider may offer distinct values from pages not present locally.
        from .model import ColumnCache
        from .filters import fold
        from .formatting import parse_number, parse_date_period
        model = proxy.sourceModel()
        column = model.get_column(col)
        cache = ColumnCache()
        for value in remote:
            text = "" if value == empty_label else str(value)
            cache.folded.append(fold(text))
            if column.type == "number":
                cache.num.append(model.parse_value(col, text) if column.value_parser else parse_number(text))
            if column.type in ("date", "datetime"):
                period = parse_date_period(text)
                cache.day.append(period[0] if period else None)
        match = proxy.get_text_filter(col).matcher(cache)
        return {value for i, value in enumerate(remote) if match(i)
                and (active is None or ("" if value == empty_label else value) in active)}
    display = proxy.sourceModel().cache(col).display
    return {display[i] or empty_label for i in proxy.visible_source_rows()
            if search_rows is None or i in search_rows}
