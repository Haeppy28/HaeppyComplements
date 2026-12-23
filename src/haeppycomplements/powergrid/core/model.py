"""TableModel: Qt model of PowerGrid with per-column caches.

The model keeps the original row objects (dicts, objects or sequences) in
``rows()`` and a normalised list of values per row.  For every column it
builds a :class:`ColumnCache` (display text, folded text, number, day, sort
key) once in :meth:`TableModel.set_rows`; filtering, sorting, summaries and
the value-filter popup read those lists instead of calling ``data()``.
"""

import datetime as _dt
import logging
import math
from dataclasses import replace
from typing import Any, Callable, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal
from PySide6.QtGui import QBrush, QColor

from .change_tracker import ChangeTracker
from .value_formatter import formatted_cell, interpret
from .validation import validate, empty
from .column_def import ColumnDef
from .filters import fold
from .formatting import (
    format_date, get_number_format, make_date_cell_builder, parse_date,
    to_float,
)

log = logging.getLogger("haeppycomplements.powergrid")

# Custom roles.
SORT_ROLE = Qt.ItemDataRole.UserRole + 1     # sortable key (None when empty)
BADGE_ROLE = Qt.ItemDataRole.UserRole + 2    # (label, role) of a badge cell
RAW_ROLE = Qt.ItemDataRole.UserRole + 3      # original cell value


_INVALID = object()


class ColumnCache:
    """Parallel lists, indexed by source row, for one column."""

    __slots__ = ("display", "folded", "num", "day", "sort", "parsed")

    def __init__(self):
        self.display: List[str] = []
        self.folded: List[str] = []
        self.num: List[Optional[float]] = []
        self.day: List[Optional[int]] = []
        self.sort: List[Any] = []
        self.parsed = []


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

    formattingError = Signal(object, str, str, str)
    cellChanged = Signal(object, str, object, object)
    rowModified = Signal(object, bool)
    changesChanged = Signal(int, int)
    validationFailed = Signal(object, str, object, str)
    validationCleared = Signal(object, str)
    errorsChanged = Signal(int)
    changesAccepted = Signal(object)
    changesReverted = Signal(object)

    def __init__(self, columns: List[ColumnDef], rows=None, parent=None, *,
                 track_changes=False, validate_on_edit=True):
        super().__init__(parent)
        self.page_edits = None
        self.tracker = ChangeTracker(track_changes)
        self.validate_on_edit = validate_on_edit
        self.errors = {}
        self._attempts = set()
        self._ids = []
        self._positions = {}
        self._next_id = 0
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
            self.set_rows(rows)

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

    def _block(self, i, values, start=0):
        column = self._columns[i]
        build = self._builders[i]
        if not column.custom_values:
            return [build(row[i]) for row in values]
        result = []
        for pos, row in enumerate(values, start):
            key = row[self._key_col] if self._key_col is not None else pos
            if self.tracker.enabled and self._key_col is None and pos < len(self._ids):
                key = self._ids[pos]
            value = self.parse_value(i, row[i], key)
            result.append(formatted_cell(column, build, row[i], value, key, self.formattingError.emit))
        return result

    def parse_value(self, col, raw, key=None):
        return interpret(self._columns[col], raw, key, self.formattingError.emit)

    def interpreted(self, row, col):
        parsed = self._caches[col].parsed
        return parsed[row] if parsed else self._values[row][col]

    def interpreted_row(self, row):
        return {name: self.interpreted(row, col) for col, name in enumerate(self._keys)}

    def _build_caches(self, prepared=None):
        values = self._values
        for ci in range(len(self._builders)):
            if prepared and ci in prepared:
                self._caches[ci] = prepared[ci]
                continue
            cache = ColumnCache()
            cells = self._block(ci, values)
            for attr, items in zip(ColumnCache.__slots__, zip(*cells)):
                setattr(cache, attr, list(items))
            self._caches[ci] = cache

    def set_rows(self, rows, *, prepared=None):
        """Replace all rows (resets the model)."""
        data = list(rows or [])
        values = [self._extract(r) for r in data]
        ids = []
        if self.tracker.enabled:
            ids = [v[self._key_col] if self._key_col is not None else i
                   for i, v in enumerate(values)]
            if None in ids or len(set(ids)) != len(ids):
                raise ValueError("Tracking requires unique non-null row keys")
        old_keys = list(self.tracker.originals)
        self.beginResetModel()
        self._rows, self._values = data, values
        self._ids = ids
        self._positions = {k: i for i, k in enumerate(ids)}
        self._next_id = len(data)
        self.tracker = ChangeTracker(self.tracker.enabled)
        self._build_caches(prepared)
        self.endResetModel()
        self.clear_errors()
        for key in old_keys:
            self.rowModified.emit(key, False)
        if old_keys:
            self.changesChanged.emit(0, 0)

    def receive_page(self, records, edits, append):
        """Install an external block without discarding the edit journal."""
        data = edits.prepare(self, records, append)
        values = [self._extract(r) for r in data]
        ids = [v[self._key_col] for v in values] if self.tracker.enabled else []
        offset = len(self._rows) if append else 0
        cells = [self._block(i, values, offset) for i in range(len(self._builders))]
        self.page_edits = edits
        start = len(self._rows) if append else 0
        if append and not data:
            return
        if append:
            self.beginInsertRows(QModelIndex(), start, start + len(data) - 1)
        else:
            self.beginResetModel()
            self._rows, self._values, self._ids, self._positions = [], [], [], {}
            self._caches = [ColumnCache() for _ in self._columns]
        self._rows.extend(data)
        self._values.extend(values)
        self._ids.extend(ids)
        self._positions.update((k, start + i) for i, k in enumerate(ids))
        self._next_id = len(self._rows)
        for cache, block in zip(self._caches, cells):
            for attr, items in zip(ColumnCache.__slots__, zip(*block)):
                getattr(cache, attr).extend(items)
        if append:
            self.endInsertRows()
        else:
            self.endResetModel()

    def pending_row(self, key):
        pos = self.find_row_by_key(key)
        if pos >= 0:
            return self.row_object(pos)
        if self.page_edits is not None:
            return self.page_edits.rows[key]
        raise KeyError(key)

    def append_row(self, row):
        values = self._extract(row)
        if self.tracker.enabled:
            key = values[self._key_col] if self._key_col is not None else self._next_id
            if key is None or key in self._positions:
                raise ValueError("Tracking requires unique non-null row keys")
            self._positions[key] = len(self._ids)
            self._ids.append(key)
            self._next_id += 1
        self.beginResetModel()
        self._rows.append(row)
        self._values.append(values)
        for col, cache in enumerate(self._caches):
            cell = self._block(col, [values], len(self._rows) - 1)[0]
            for attr, item in zip(ColumnCache.__slots__, cell):
                getattr(cache, attr).append(item)
        self.endResetModel()

    def remove_row(self, source_row: int) -> bool:
        if not 0 <= source_row < len(self._rows):
            return False
        key = self.row_key(source_row)
        if self.tracker.enabled and key in self.tracker.originals:
            self.tracker.forget(key)
            self.rowModified.emit(key, False)
            self._notify_counts()
        if self.errors:
            self.clear_errors(key)
            if not self.tracker.enabled and self._key_col is None:
                def shift(k):
                    return k - 1 if k > source_row else k
                self.errors = {(shift(k), c): replace(e, row_key=shift(k))
                               for (k, c), e in self.errors.items()}
                self._attempts = {(shift(k), c) for k, c in self._attempts}
        self.beginResetModel()
        if self.tracker.enabled:
            del self._ids[source_row]
            self._positions = {k: i for i, k in enumerate(self._ids)}
        del self._rows[source_row]
        del self._values[source_row]
        for cache in self._caches:
            for attr in ColumnCache.__slots__:
                items = getattr(cache, attr)
                if items:
                    del items[source_row]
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
        """Explicit key, stable tracking ID, or source index in legacy mode."""
        if source_row is None or not 0 <= source_row < len(self._values):
            return None
        if self.tracker.enabled:
            return self._ids[source_row]
        if self._key_col is not None:
            return self._values[source_row][self._key_col]
        return source_row

    def find_row_by_key(self, key) -> int:
        """Source row of ``key`` or -1."""
        if self.tracker.enabled:
            return self._positions.get(key, -1)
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
        column = self._columns[col]
        if column.preserve_display or column.value_parser:
            return "" if value is None else str(value)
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
        if not self._allowed(index.row(), col):
            return flags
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
    def row_dict(self, row):
        return dict(zip(self._keys, self._values[row]))

    def _allowed(self, row, col):
        column = self._columns[col]
        if self.tracker.enabled and (col == self._key_col or col in self.badge_cols
                                     or not (column.editable or col in self.checkbox_cols)):
            return False
        if col in self.checkbox_cols and not column.checkable:
            return False
        return column.editable_if is None or bool(column.editable_if(self.interpreted_row(row)))

    def _notify_counts(self):
        self.changesChanged.emit(len(self.tracker.originals), self.tracker.count)

    def _clear(self, pair):
        self._attempts.discard(pair)
        if self.errors.pop(pair, None) is not None:
            self.validationCleared.emit(*pair)
            self.errorsChanged.emit(len(self.errors))

    def clear_errors(self, key=None):
        for pair in list(self.errors):
            if key is None or pair[0] == key:
                self._clear(pair)

    def _check(self, row, col, raw, new, attempt):
        column = self._columns[col]
        key = self.row_key(row)
        pair = key, column.key
        error = validate(column, key, raw, new,
                         self.interpreted_row(row) if column.validator else {},
                         invalid=new is _INVALID)
        if error is None:
            if self.errors:
                self._clear(pair)
            return True
        self.errors[pair] = error
        if attempt:
            self._attempts.add(pair)
        self.validationFailed.emit(key, column.key, raw, error.message)
        self.errorsChanged.emit(len(self.errors))
        return False

    def validate_cell(self, row, col):
        pair = self.row_key(row), self._keys[col]
        attempt = pair in self._attempts
        raw = self.errors[pair].value if attempt else self._values[row][col]
        if not attempt and self._columns[col].custom_values:
            value = self.interpreted(row, col)
            if value is None and not empty(raw):
                value = _INVALID
        else:
            value = self._coerce(col, row, raw) if attempt or not empty(raw) else raw
        return self._check(row, col, raw, value, attempt)

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid():
            return False
        row, col = index.row(), index.column()
        if not self._allowed(row, col):
            return False
        if col in self.checkbox_cols and role == Qt.ItemDataRole.CheckStateRole:
            value = new = getattr(value, "value", value) == Qt.CheckState.Checked.value
        elif role == Qt.ItemDataRole.EditRole:
            new = self._coerce(col, row, value)
        else:
            return False
        if not self._apply(row, col, value, new):
            return False
        self.dataChanged.emit(index, index, [role])
        return True

    def _apply(self, row, col, raw, new):
        if self.validate_on_edit or new is _INVALID:
            if not self._check(row, col, raw, new, True):
                return False
        elif self.errors:
            self._clear((self.row_key(row), self._keys[col]))
        column = self._columns[col]
        if column.preserve_display or column.value_parser:
            return self._commit(row, col, raw, parsed=new)
        return self._commit(row, col, new)

    def _commit(self, row, col, new, parsed=_INVALID):
        key = self.row_key(row)
        old = self._values[row][col]
        name = self._keys[col]
        if not self._store(row, col, new, parsed):
            return False
        if old == new:
            return True
        if self.tracker.enabled:
            before = key in self.tracker.originals
            self.tracker.record(key, name, old, new)
            after = key in self.tracker.originals
            if before != after:
                self.rowModified.emit(key, after)
            self._notify_counts()
        self.cellChanged.emit(key, name, old, new)
        return True

    def accept(self, keys):
        for key in keys:
            self.tracker.forget(key)
            self.rowModified.emit(key, False)
        if keys:
            self._notify_counts()
            self.changesAccepted.emit(keys)

    def revert(self, keys=None, column=None):
        # Qt calls revert() on Escape. Keep pending edits in other cells.
        if keys is None:
            return super().revert()
        reverted = []
        for key in keys:
            row = self.find_row_by_key(key)
            originals = self.tracker.originals.get(key, {})
            names = list(originals) if column is None else [column]
            if column is None:
                self.clear_errors(key)
            else:
                self._clear((key, column))
            for name in names:
                if name in originals:
                    col = self._keys.index(name)
                    if row < 0 and self.page_edits is not None:
                        self.page_edits.revert(self, key, name, originals[name])
                        if not reverted or reverted[-1] != key:
                            reverted.append(key)
                        continue
                    if not self._commit(row, col, originals[name]):
                        continue
                    index = self.index(row, col)
                    self.dataChanged.emit(index, index, [])
                    if not reverted or reverted[-1] != key:
                        reverted.append(key)
        if reverted:
            self.changesReverted.emit(reverted)

    def _coerce(self, col, row, value):
        column = self._columns[col]
        if column.value_parser or column.preserve_display:
            if empty(value):
                return None
            parsed = self.parse_value(col, value, self.row_key(row))
            return parsed if parsed is not None else _INVALID
        if col in self.number_cols:
            try:
                num = to_float(value)
            except OverflowError:
                return _INVALID
            return num if num is not None and math.isfinite(num) else _INVALID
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

    def _store(self, row, col, new, parsed=_INVALID):
        """Write the original representation and update its derived values."""
        column = self._columns[col]
        if column.custom_values:
            key = self.row_key(row)
            if parsed is _INVALID:
                parsed = self.parse_value(col, new, key)
            cells = formatted_cell(column, self._builders[col], new, parsed, key,
                                   self.formattingError.emit)
        else:
            cells = self._builders[col](new)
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
                return False
        self._values[row][col] = new
        cache = self._caches[col]
        cache.display[row], cache.folded[row], cache.num[row] = cells[0], cells[1], cells[2]
        cache.day[row], cache.sort[row] = cells[3], cells[4]
        if column.custom_values:
            cache.parsed[row] = cells[5]
        return True

    def set_all_checkbox(self, col: int, checked: bool) -> bool:
        """Mark or unmark every row of a checkbox column."""
        if col not in self.checkbox_cols or not self._values:
            return False
        checked = bool(checked)
        changed = False
        for row in range(len(self._values)):
            if bool(self._values[row][col]) != checked:
                if self._allowed(row, col) and self._apply(row, col, checked, checked):
                    changed = True
        if changed:
            top = self.index(0, col)
            bottom = self.index(len(self._values) - 1, col)
            self.dataChanged.emit(top, bottom, [Qt.ItemDataRole.CheckStateRole])
        return changed
