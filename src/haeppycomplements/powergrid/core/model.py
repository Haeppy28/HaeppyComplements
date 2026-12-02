"""TableModel: Qt model of PowerGrid with per-column caches.

The model keeps the original row objects (dicts, objects or sequences) in
``rows()`` and a normalised list of values per row.  For every column it
builds a :class:`ColumnCache` (display text, folded text, number, day, sort
key) once in :meth:`TableModel.set_rows`; filtering, sorting, summaries and
the value-filter popup read those lists instead of calling ``data()``.
"""

import datetime as _dt
import logging
from typing import Any, Callable, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from .column_def import ColumnDef
from .filters import fold
from .formatting import (
    format_date, get_number_format, make_date_cell_builder, parse_date,
    parse_number, to_float,
)

log = logging.getLogger("haeppycomplements.powergrid")

# Custom roles.
SORT_ROLE = Qt.ItemDataRole.UserRole + 1     # sortable key (None when empty)
BADGE_ROLE = Qt.ItemDataRole.UserRole + 2    # (label, role) of a badge cell
RAW_ROLE = Qt.ItemDataRole.UserRole + 3      # original cell value


class ColumnCache:
    """Parallel lists, indexed by source row, for one column."""

    __slots__ = ("display", "folded", "num", "day", "sort")

    def __init__(self):
        self.display: List[str] = []
        self.folded: List[str] = []
        self.num: List[Optional[float]] = []
        self.day: List[Optional[int]] = []
        self.sort: List[Any] = []


def _text_cell(value):
    text = "" if value is None else str(value)
    folded = fold(text)
    return text, folded, None, None, (folded or None)


def _make_number_cell(pattern: Optional[str]) -> Callable:
    fmt = get_number_format(pattern)

    def build(value):
        num = to_float(value)
        if num is None:
            text = "" if value is None else str(value)
            return text, fold(text), None, None, None
        text = fmt.format(num)
        return text, fold(text), num, None, num
    return build


def _make_date_cell(pattern: Optional[str], with_time: bool) -> Callable:
    builder = make_date_cell_builder(pattern, with_time)

    def build(value):
        text, day, sort_value = builder(value)
        return text, fold(text), None, day, sort_value
    return build


def _check_cell(value):
    return "", "", None, None, 1 if value else 0


def _make_cell_builder(col: ColumnDef) -> Callable:
    if col.type == "number":
        return _make_number_cell(col.effective_format)
    if col.type == "date":
        return _make_date_cell(col.effective_format, False)
    if col.type == "datetime":
        return _make_date_cell(col.effective_format, True)
    if col.type == "checkbox":
        return _check_cell
    return _text_cell


class TableModel(QAbstractTableModel):
    """Source model of the grid."""

    def __init__(self, columns: List[ColumnDef], rows=None, parent=None):
        super().__init__(parent)
        self._columns = list(columns)
        self._keys = [c.key for c in self._columns]
        self._builders = [_make_cell_builder(c) for c in self._columns]
        self._rows: List[Any] = []
        self._values: List[list] = []
        self._caches: List[ColumnCache] = [ColumnCache() for _ in self._columns]
        self._key_col = next((i for i, c in enumerate(self._columns) if c.is_key), None)
        self.editable_cols = {i for i, c in enumerate(self._columns) if c.editable}
        self.checkbox_cols = {i for i, c in enumerate(self._columns) if c.type == "checkbox"}
        self.date_cols = {i for i, c in enumerate(self._columns) if c.type in ("date", "datetime")}
        self.number_cols = {i for i, c in enumerate(self._columns) if c.type == "number"}
        self.combo_cols = {i for i, c in enumerate(self._columns) if c.type == "combo"}
        self.badge_cols = {i for i, c in enumerate(self._columns) if c.type == "badge"}
        if rows:
            self._load(rows)

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def _extract(self, row) -> list:
        n = len(self._keys)
        if isinstance(row, dict):
            return [row.get(k) for k in self._keys]
        if isinstance(row, (list, tuple)):
            vals = list(row[:n])
            if len(vals) < n:
                vals.extend([None] * (n - len(vals)))
            return vals
        return [getattr(row, k, None) for k in self._keys]

    def _load(self, rows):
        self._rows = list(rows)
        self._values = [self._extract(r) for r in self._rows]
        self._build_caches()

    def _build_caches(self):
        values = self._values
        for ci, build in enumerate(self._builders):
            cache = ColumnCache()
            cells = [build(v[ci]) for v in values]
            if cells:
                disp, folded, num, day, srt = (list(t) for t in zip(*cells))
                cache.display, cache.folded, cache.num = disp, folded, num
                cache.day, cache.sort = day, srt
            self._caches[ci] = cache

    def set_rows(self, rows):
        """Replace all rows (resets the model)."""
        self.beginResetModel()
        self._load(rows or [])
        self.endResetModel()

    def append_row(self, row):
        self.beginResetModel()
        self._rows.append(row)
        self._values.append(self._extract(row))
        self._build_caches()
        self.endResetModel()

    def remove_row(self, source_row: int) -> bool:
        if not 0 <= source_row < len(self._rows):
            return False
        self.beginResetModel()
        del self._rows[source_row]
        del self._values[source_row]
        self._build_caches()
        self.endResetModel()
        return True

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------
    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._columns)

    def rows(self) -> list:
        return list(self._rows)

    def row_object(self, source_row: int):
        return self._rows[source_row]

    def get_column(self, col: int) -> Optional[ColumnDef]:
        return self._columns[col] if 0 <= col < len(self._columns) else None

    def get_headers(self) -> List[str]:
        return [c.title for c in self._columns]

    def cache(self, col: int) -> ColumnCache:
        return self._caches[col]

    def get_raw_value(self, row: int, col: int):
        if 0 <= row < len(self._values) and 0 <= col < len(self._columns):
            return self._values[row][col]
        return None

    def row_values(self, source_row: int) -> list:
        return self._values[source_row]

    def row_key(self, source_row: int):
        """Key emitted in signals: ``is_key`` column value or the row index."""
        if source_row is None or not 0 <= source_row < len(self._values):
            return None
        if self._key_col is not None:
            return self._values[source_row][self._key_col]
        return source_row

    def find_row_by_key(self, key) -> int:
        """Source row of ``key`` or -1."""
        if self._key_col is None:
            return key if isinstance(key, int) and 0 <= key < len(self._rows) else -1
        col = self._key_col
        for i, v in enumerate(self._values):
            if v[col] == key:
                return i
        return -1

    def display_text(self, source_row: int, col: int) -> str:
        return self._caches[col].display[source_row]

    # ------------------------------------------------------------------
    # Qt model interface
    # ------------------------------------------------------------------
    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row, col = index.row(), index.column()
        if row >= len(self._values) or col >= len(self._columns):
            return None
        cdef = self._columns[col]
        if role == Qt.ItemDataRole.DisplayRole:
            if col in self.checkbox_cols:
                return None
            text = self._caches[col].display[row]
            return text if text or not cdef.empty_text else cdef.empty_text
        if role == Qt.ItemDataRole.CheckStateRole:
            if col in self.checkbox_cols:
                return (Qt.CheckState.Checked if self._values[row][col]
                        else Qt.CheckState.Unchecked)
            return None
        if role == Qt.ItemDataRole.EditRole:
            return self._edit_value(row, col)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            al = cdef.effective_alignment
            v = Qt.AlignmentFlag.AlignVCenter
            if al == "right":
                return Qt.AlignmentFlag.AlignRight | v
            if al == "center":
                return Qt.AlignmentFlag.AlignHCenter | v
            return Qt.AlignmentFlag.AlignLeft | v
        if role == SORT_ROLE:
            return self._caches[col].sort[row]
        if role == BADGE_ROLE:
            text = self._caches[col].display[row]
            return (text, cdef.badges.get(text)) if text else None
        if role == RAW_ROLE:
            return self._values[row][col]
        if role == Qt.ItemDataRole.ForegroundRole and cdef.foreground:
            return self._brush(cdef.foreground, row)
        if role == Qt.ItemDataRole.BackgroundRole and cdef.background:
            return self._brush(cdef.background, row)
        return None

    def _brush(self, spec, row):
        color = spec(self._values[row]) if callable(spec) else spec
        return QBrush(QColor(color)) if color else None

    def _edit_value(self, row, col):
        value = self._values[row][col]
        if col in self.number_cols:
            num = to_float(value)
            if num is None:
                return "" if value is None else str(value)
            text = repr(num) if num != int(num) else str(int(num))
            return text.replace(".", ",")
        if col in self.date_cols:
            return parse_date(value, self._columns[col].effective_format)
        return "" if value is None else value

    def flags(self, index):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        col = index.column()
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        cdef = self._columns[col]
        if col in self.checkbox_cols and cdef.checkable:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        if col in self.editable_cols and col not in self.badge_cols:
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._columns[section].title if 0 <= section < len(self._columns) else ""
        return None

    # ------------------------------------------------------------------
    # Editing
    # ------------------------------------------------------------------
    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid():
            return False
        row, col = index.row(), index.column()
        if col in self.checkbox_cols and role == Qt.ItemDataRole.CheckStateRole:
            # In PySide6 Qt.CheckState is a plain Enum: normalise with .value.
            state = getattr(value, "value", value)
            new = state == Qt.CheckState.Checked.value
        elif role == Qt.ItemDataRole.EditRole:
            new = self._coerce(col, row, value)
            if new is _INVALID:
                return False
        else:
            return False
        self._store(row, col, new)
        self.dataChanged.emit(index, index, [role])
        return True

    def _coerce(self, col, row, value):
        if col in self.number_cols:
            if isinstance(value, str):
                num = parse_number(value)
                if num is None:
                    return _INVALID
                return num
            return to_float(value) if to_float(value) is not None else _INVALID
        if col in self.date_cols:
            current = self._values[row][col]
            d = parse_date(value, self._columns[col].effective_format)
            if d is None:
                return _INVALID
            if isinstance(current, str):
                return format_date(d, self._columns[col].effective_format)
            if isinstance(current, _dt.datetime):
                return _dt.datetime(d.year, d.month, d.day,
                                    current.hour, current.minute, current.second)
            return d
        return value

    def _store(self, row, col, new):
        """Write ``new`` to the original row object and refresh the caches."""
        self._values[row][col] = new
        obj = self._rows[row]
        key = self._keys[col]
        if isinstance(obj, dict):
            obj[key] = new
        elif isinstance(obj, tuple):
            lst = list(obj)
            while len(lst) <= col:
                lst.append(None)
            lst[col] = new
            self._rows[row] = lst
        elif isinstance(obj, list):
            while len(obj) <= col:
                obj.append(None)
            obj[col] = new
        else:
            try:
                setattr(obj, key, new)
            except AttributeError:
                log.warning("Cannot assign attribute %r on %r", key, obj)
        cells = self._builders[col](new)
        cache = self._caches[col]
        cache.display[row], cache.folded[row], cache.num[row] = cells[0], cells[1], cells[2]
        cache.day[row], cache.sort[row] = cells[3], cells[4]

    def set_all_checkbox(self, col: int, checked: bool) -> bool:
        """Mark or unmark every row of a checkbox column."""
        if col not in self.checkbox_cols or not self._values:
            return False
        checked = bool(checked)
        changed = False
        for row in range(len(self._values)):
            if bool(self._values[row][col]) != checked:
                self._store(row, col, checked)
                changed = True
        if changed:
            top = self.index(0, col)
            bottom = self.index(len(self._values) - 1, col)
            self.dataChanged.emit(top, bottom, [Qt.ItemDataRole.CheckStateRole])
        return changed


_INVALID = object()
