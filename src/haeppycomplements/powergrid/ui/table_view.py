"""PowerGrid: the table widget (model + proxy + two-tier header + summary bar)."""

import contextlib
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QEvent, QPoint, QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMenu,
    QMessageBox, QPushButton, QSizePolicy, QSplitter, QTableView, QVBoxLayout,
    QWidget,
)

from ..core import theme, view_state
from ..core.column_def import ColumnDef, SUMMARY_OPS
from ..core.delegates import GridDelegate
from ..core.filters import (
    INVALID_BETWEEN_TIP, OPERATOR_CODES, normalize_operator,
)
from ..core.model import TableModel
from ..core.proxy import FilterProxyModel
from ..features.summaries import allowed_ops, compute_summary
from .filter_menu import EMPTY_LABEL, ColumnMenu, ValueFilterMenu
from .header import PowerHeader
from .options_menu import ColumnsPanel, build_options_menu
from .summary_bar import SummaryBar, build_summary_menu

log = logging.getLogger("haeppycomplements.powergrid")

# Placeholders {Column} of the dynamic subtable title.
_TITLE_PATTERN = re.compile(r"[{]([^}]+)[}]")
_WIDTH_DEBOUNCE_MS = 300

_CHECK_TEXT_ON = ("marcado", "marcada", "true", "1", "si", "sí", "verdadero")
_CHECK_TEXT_OFF = ("desmarcado", "desmarcada", "false", "0", "no", "falso")


class _GridTableView(QTableView):
    """QTableView that can recompute its geometry when the header height changes."""

    def refresh_geometry(self):
        self.updateGeometries()


class PowerGrid(QWidget):
    """Advanced table: filters in the header, summary bar, movable columns.

    See ``ColumnDef`` for the column options.  Rows may be dicts (by column
    key), objects (attribute named like the key) or sequences (by column
    position).
    """

    rowSelected = Signal(object)      # key of the current row, None if none
    rowActivated = Signal(object)     # double click or Enter/Return
    filtersChanged = Signal()
    stateChanged = Signal(dict)       # column order/width/visibility, sort, summary...
    # Lazy subtables: asks the host for the rows of the expanded row's key.
    subtableKeyRequested = Signal(object)

    def __init__(self, columns, rows=None, parent=None, *, filters: bool = True,
                 summary: bool = False, sortable: bool = True, editable: bool = False,
                 zebra: bool = True, row_height: int = 30, debounce_ms: int = 250,
                 style: str = "light", tokens: Optional[Dict[str, str]] = None,
                 context_menu: bool = True):
        super().__init__(parent)
        self._columns: List[ColumnDef] = list(columns or [])
        keys = [c.key for c in self._columns]
        if len(set(keys)) != len(keys):
            raise ValueError("Column keys must be unique")
        self._key_index = {k: i for i, k in enumerate(keys)}
        self._filters_initial = bool(filters)
        self._summary_enabled = bool(summary)
        self._sortable = bool(sortable)
        self._editable = bool(editable)
        self._zebra = bool(zebra)
        self._row_height = int(row_height)
        self._debounce_ms = int(debounce_ms)
        self._context_menu = bool(context_menu)
        self._style_name = style or "light"
        self._user_tokens: Dict[str, str] = dict(tokens or {})
        self._tokens: Dict[str, str] = {}
        self._sort: Optional[Tuple[str, str]] = None
        self._summary_ops: Dict[str, Optional[str]] = {}
        self._manual_filters: Dict[int, Tuple[str, str]] = {}
        self._pending_filter_cols: List[int] = []
        self._last_width: Dict[str, int] = {c.key: c.width for c in self._columns}
        self._state_silent = 0
        self._last_key: Any = None
        self._options_popup = None

        # Subtables (a nested PowerGrid created lazily on first use).
        self._sub_grid: Optional["PowerGrid"] = None
        self._sub_container: Optional[QWidget] = None
        self._sub_slot: Optional[QWidget] = None
        self._sub_columns: Optional[List[ColumnDef]] = None
        self._sub_config: Dict[str, Any] = {}
        self._subtable_data: Any = {}
        self._expandable = False
        self._current_sub_row = -1
        self._sub_loader = None
        self._pending_sub_data = None
        self._pending_sub_key = None
        self._sub_open = False
        self._sub_title = None
        self._sub_title_label: Optional[QLabel] = None

        self._build_ui()
        self._apply_style()
        for cdef in self._columns:
            if cdef.summary and cdef.summary in allowed_ops(cdef.type):
                self._summary_ops[cdef.key] = cdef.summary
            elif cdef.summary:
                log.warning("Summary %r is not available for %s column %r",
                            cdef.summary, cdef.type, cdef.key)
        self._model.set_rows(rows or [])
        self.reset_columns(_emit=False)
        self._header.set_filters_visible(self._filters_initial)
        self._update_summaries()
        QTimer.singleShot(0, self._relayout_summary)

    # ==================================================================
    # Construction
    # ==================================================================
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._model = TableModel(self._columns, None, self)
        self._proxy = FilterProxyModel(self)
        self._proxy.setSourceModel(self._model)

        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._table = _GridTableView()
        self._header = PowerHeader(self._columns, self._table)
        self._table.setHorizontalHeader(self._header)
        self._table.setModel(self._proxy)
        self._header.set_check_state_getter(self._header_check_state)
        self._header.build_editors()

        self._delegate = GridDelegate(lambda: self._tokens, self._table)
        self._table.setItemDelegate(self._delegate)
        self._table.setFrameShape(QTableView.Shape.NoFrame)
        self._table.verticalHeader().hide()
        self._table.verticalHeader().setDefaultSectionSize(self._row_height)
        self._table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(self._zebra)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._table.setSortingEnabled(False)
        self._table.setWordWrap(False)
        self._table.setTextElideMode(Qt.TextElideMode.ElideRight)
        if not self._editable:
            self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        if self._context_menu:
            self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self._table.customContextMenuRequested.connect(self._show_data_context_menu)
        main_layout.addWidget(self._table, 1)

        # Parent first: a parentless widget made visible flashes as its own window.
        self._summary_bar = SummaryBar(len(self._columns), self)
        main_layout.addWidget(self._summary_bar)
        self._summary_bar.setVisible(self._summary_enabled)

        self._splitter = QSplitter(Qt.Orientation.Vertical)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(2)
        self._splitter.addWidget(main)
        self._sub_slot = QWidget()
        self._sub_slot.setMinimumHeight(60)
        self._sub_slot.setVisible(False)
        self._splitter.addWidget(self._sub_slot)
        outer.addWidget(self._splitter, 1)

        # Debounce of typing in the filter boxes.
        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(self._debounce_ms)
        self._filter_timer.timeout.connect(self._apply_pending_filters)
        # Debounce of column width changes (stateChanged).
        self._width_timer = QTimer(self)
        self._width_timer.setSingleShot(True)
        self._width_timer.setInterval(_WIDTH_DEBOUNCE_MS)
        self._width_timer.timeout.connect(self._emit_state_changed)

        # Header signals.
        hdr = self._header
        hdr.filterChanged.connect(self._on_filter_typed)
        hdr.filterApplied.connect(self._apply_filter)
        hdr.sortRequested.connect(self._on_header_clicked)
        hdr.contextRequested.connect(self._show_column_menu)
        hdr.optionsClicked.connect(self.show_options_menu)
        hdr.checkAllRequested.connect(self._toggle_all_checked)
        hdr.headerHeightChanged.connect(self._table.refresh_geometry)
        hdr.sectionResized.connect(self._on_section_resized)
        hdr.sectionMoved.connect(self._on_section_moved)
        for signal in (hdr.sectionResized, hdr.sectionMoved, hdr.geometriesChanged,
                       hdr.sectionCountChanged):
            signal.connect(self._relayout_summary)
        hsb = self._table.horizontalScrollBar()
        hsb.valueChanged.connect(hdr.relayout)
        hsb.valueChanged.connect(self._relayout_summary)
        hsb.rangeChanged.connect(self._relayout_summary)
        self._table.viewport().installEventFilter(self)
        self._summary_bar.cellClicked.connect(self._on_summary_cell_clicked)

        # Model / selection signals.
        self._proxy.refreshed.connect(self._on_proxy_refreshed)
        self._model.dataChanged.connect(self._on_data_edited)
        self._table.selectionModel().currentRowChanged.connect(
            lambda *_: self._check_selection_changed())
        self._table.activated.connect(self._on_activated)
        self._proxy.modelReset.connect(self._header.relayout)

    # ==================================================================
    # Style and tokens
    # ==================================================================
    def tokens(self) -> Dict[str, str]:
        """Current theme tokens (style defaults merged with user tokens)."""
        return dict(self._tokens)

    def set_tokens(self, tokens: Dict[str, str]):
        """Merge ``tokens`` into the current ones and re-apply the style."""
        self._user_tokens.update(tokens or {})
        self._apply_style()

    def set_style(self, style: str):
        """Load ``"light"``, ``"dark"`` or the path of a ``.qss`` file."""
        previous = self._style_name
        self._style_name = style or "light"
        if not self._apply_style():
            self._style_name = previous

    def _apply_style(self) -> bool:
        try:
            rules, base = theme.load_style(self._style_name)
        except (OSError, ValueError) as exc:
            log.warning("Cannot load style %r: %s", self._style_name, exc)
            if not self._tokens:  # first application: fall back to light
                rules, base = theme.load_style("light")
            else:
                return False
        tokens = dict(base)
        tokens.update(self._user_tokens)
        self._tokens = tokens
        # Render-only token: path of the check mark of checked menu items.
        render_tokens = dict(tokens)
        render_tokens.setdefault(
            "check_mark", theme.check_mark_path(tokens.get("accent_text", "#ffffff")))
        self.setStyleSheet(theme.render(rules, render_tokens))
        self._header.set_tokens(tokens)
        self._table.viewport().update()
        if self._sub_grid is not None:
            self._sub_grid._user_tokens = dict(self._user_tokens)
            self._sub_grid.set_style(self._style_name)
        return True

    # ==================================================================
    # Basic properties
    # ==================================================================
    @property
    def model(self) -> TableModel:
        return self._model

    @property
    def proxy(self) -> FilterProxyModel:
        return self._proxy

    @property
    def table_view(self) -> QTableView:
        return self._table

    @property
    def header(self) -> PowerHeader:
        return self._header

    @property
    def zebra(self) -> bool:
        return self._zebra

    # ==================================================================
    # Rows
    # ==================================================================
    def set_rows(self, rows):
        """Replace all rows (filters, sort and column layout are kept)."""
        self._model.set_rows(rows or [])

    def rows(self) -> list:
        """Original row objects in source order."""
        return self._model.rows()

    def visible_rows(self) -> list:
        """Row objects that pass the filters, in the displayed (sorted) order."""
        return [self._model.row_object(s) for s in self._proxy.source_rows()]

    def row_count(self) -> int:
        return self._model.rowCount()

    def visible_row_count(self) -> int:
        return self._proxy.rowCount()

    def add_row(self, row):
        self._model.append_row(row)

    def remove_row(self, source_row: int) -> bool:
        return self._model.remove_row(source_row)

    def delete_selected_row(self) -> bool:
        idx = self._table.currentIndex()
        if not idx.isValid():
            return False
        return self._model.remove_row(self._proxy.source_row(idx.row()))

    # ==================================================================
    # Selection
    # ==================================================================
    def _current_key(self):
        idx = self._table.currentIndex()
        if not idx.isValid():
            return None
        return self._model.row_key(self._proxy.source_row(idx.row()))

    def _check_selection_changed(self):
        key = self._current_key()
        if key != self._last_key:
            self._last_key = key
            self.rowSelected.emit(key)

    def selected_key(self):
        """Key of the current row (``is_key`` column value, else the row index)."""
        return self._current_key()

    def select_key(self, key) -> bool:
        """Select the row with ``key``; False if it does not exist or is filtered out."""
        src = self._model.find_row_by_key(key)
        if src < 0:
            return False
        prow = self._proxy.proxy_row(src)
        if prow < 0:
            return False
        idx = self._proxy.index(prow, self._first_visible_logical())
        self._table.setCurrentIndex(idx)
        self._table.scrollTo(idx)
        self._check_selection_changed()
        return True

    def clear_selection(self):
        self._table.clearSelection()
        self._table.selectionModel().clearCurrentIndex()
        self._check_selection_changed()

    def _on_activated(self, index):
        if index.isValid():
            self.rowActivated.emit(self._model.row_key(self._proxy.source_row(index.row())))

    def _on_proxy_refreshed(self):
        self._update_summaries()
        self._check_selection_changed()

    def _on_data_edited(self, *_args):
        self._update_summaries()

    # ==================================================================
    # Filters
    # ==================================================================
    def _col(self, key: str) -> int:
        try:
            return self._key_index[key]
        except KeyError:
            raise KeyError(f"Unknown column key {key!r}") from None

    def column_def(self, key: str) -> ColumnDef:
        return self._columns[self._col(key)]

    def column_keys(self) -> List[str]:
        """Column keys in definition order."""
        return [c.key for c in self._columns]

    def set_filter(self, key: str, operator: str, text: str):
        """Filter column ``key`` now; the header editor is updated too."""
        col = self._col(key)
        cdef = self._columns[col]
        op = normalize_operator(operator)
        if op not in OPERATOR_CODES:
            raise ValueError(f"Unknown filter operator {operator!r}")
        editor = self._header.editor(col)
        if editor is None:
            self._manual_filters[col] = (op, text or "")
            self._proxy.set_text_filter(col, op, text or "")
            self.filtersChanged.emit()
            return
        if editor.combo is not None:
            low = (text or "").strip().lower()
            state = True if low in _CHECK_TEXT_ON else False if low in _CHECK_TEXT_OFF else None
            editor.set_check_state(state)
        else:
            editor.set_operator(op)
            editor.set_text(text or "")
        self._filter_timer.stop()
        self._pending_filter_cols = [c for c in self._pending_filter_cols if c != col]
        self._apply_filter(col)

    def filter_of(self, key: str) -> Tuple[str, str]:
        """``(operator_code, text)`` currently set for ``key``."""
        col = self._col(key)
        editor = self._header.editor(col)
        if editor is None:
            return self._manual_filters.get(col, (self._columns[col].filter_operator, ""))
        if editor.combo is not None:
            state = editor.check_state()
            return "eq", ("" if state is None else "Marcado" if state else "Desmarcado")
        return editor.operator(), editor.text()

    def _on_filter_typed(self, col: int):
        if col not in self._pending_filter_cols:
            self._pending_filter_cols.append(col)
        self._filter_timer.start()

    def _apply_pending_filters(self):
        cols, self._pending_filter_cols = self._pending_filter_cols, []
        for col in cols:
            self._apply_filter(col, emit=False)
        if cols:
            self.filtersChanged.emit()

    def _apply_filter(self, col: int, emit: bool = True):
        editor = self._header.editor(col)
        if editor is None:
            return
        if editor.combo is not None:
            self._proxy.set_checkbox_filter(col, editor.check_state())
        else:
            compiled = self._proxy.set_text_filter(col, editor.operator(), editor.text())
            editor.set_invalid(compiled.invalid, INVALID_BETWEEN_TIP)
        if emit:
            self.filtersChanged.emit()

    def clear_filters(self):
        """Remove every filter (boxes and value filters)."""
        self._filter_timer.stop()
        self._pending_filter_cols = []
        for editor in self._header.editors().values():
            editor.clear()
        self._manual_filters.clear()
        self._proxy.clear_all_filters()
        self.filtersChanged.emit()

    def has_filters(self) -> bool:
        if self._proxy.has_active_filters() or self._manual_filters:
            return True
        return any(not ed.is_empty() for ed in self._header.editors().values())

    def column_has_filter(self, col: int) -> bool:
        editor = self._header.editor(col)
        if editor is not None and not editor.is_empty():
            return True
        return self._proxy.column_has_filter(col) or col in self._manual_filters

    def clear_column_filter(self, col: int):
        """Clear the box and the value filter of one column."""
        editor = self._header.editor(col)
        if editor is not None:
            editor.clear()
        self._manual_filters.pop(col, None)
        self._pending_filter_cols = [c for c in self._pending_filter_cols if c != col]
        self._proxy.clear_column_filters(col)
        self.filtersChanged.emit()

    def set_filters_visible(self, visible: bool):
        """Show or hide the filter tier of the header."""
        visible = bool(visible)
        if visible == self._header.filters_visible():
            return
        self._header.set_filters_visible(visible)
        self._emit_state_changed()

    def filters_visible(self) -> bool:
        return self._header.filters_visible()

    # -- value filter popup ("Filtrar por valores…") --------------------------
    def _value_filter_values(self, col: int) -> List[str]:
        """Available display values of ``col`` after the OTHER columns' filters."""
        cache = self._model.cache(col)
        rows = self._proxy.visible_source_rows(ignore_col=col)
        seen: Dict[str, Any] = {}
        has_empty = False
        for r in rows:
            text = cache.display[r]
            if text == "":
                has_empty = True
            elif text not in seen:
                seen[text] = cache.sort[r] if cache.sort[r] is not None else cache.folded[r]
        try:
            values = sorted(seen, key=seen.__getitem__)
        except TypeError:
            values = sorted(seen)
        if has_empty:
            values.append(EMPTY_LABEL)
        return values

    def build_value_filter_menu(self, col: int) -> ValueFilterMenu:
        cdef = self._columns[col]
        selected = self._proxy.get_value_filter(col)
        if selected is not None:
            selected = {EMPTY_LABEL if v == "" else v for v in selected}
        menu = ValueFilterMenu(
            col, cdef.title, self._value_filter_values(col), self,
            selected_values=selected, col_type=cdef.type,
            date_format=cdef.effective_format if cdef.type == "date" else None)
        menu.valueFilterChanged.connect(self._on_value_filter)
        menu.clearFilterRequested.connect(self.clear_column_value_filter)
        return menu

    def _open_value_filter(self, col: int):
        menu = self.build_value_filter_menu(col)
        x = self._header.sectionViewportPosition(col)
        menu.popup(self._header.mapToGlobal(QPoint(x, self._header.height())))
        self._options_popup = menu

    def _on_value_filter(self, col: int, selected_values):
        """Excel logic: all available values checked means no filter."""
        available = set(self._value_filter_values(col))
        chosen = set(selected_values)
        if chosen == available:
            self._proxy.set_value_filter(col, None)
        else:
            self._proxy.set_value_filter(
                col, {"" if v == EMPTY_LABEL else v for v in chosen})
        self.filtersChanged.emit()

    def clear_column_value_filter(self, col: int):
        self._proxy.set_value_filter(col, None)
        self.filtersChanged.emit()

    # ==================================================================
    # Sorting
    # ==================================================================
    def sort_by(self, key: str, order: Optional[str]):
        """Sort by ``key`` (``"asc"``/``"desc"``); ``None`` restores source order."""
        if not self._sortable:
            return
        if order is None:
            self._sort = None
            self._proxy.sort(-1)
            self._header.set_sort(-1)
        else:
            if order not in ("asc", "desc"):
                raise ValueError("order must be 'asc', 'desc' or None")
            col = self._col(key)
            desc = order == "desc"
            self._proxy.sort(col, Qt.SortOrder.DescendingOrder if desc
                             else Qt.SortOrder.AscendingOrder)
            self._header.set_sort(col, desc)
            self._sort = (key, order)
        self._emit_state_changed()

    def sort_state(self) -> Optional[Tuple[str, str]]:
        return self._sort

    def _on_header_clicked(self, col: int):
        """Click cycle: ascending -> descending -> no sort."""
        if not self._sortable:
            return
        key = self._columns[col].key
        if self._sort is None or self._sort[0] != key:
            self.sort_by(key, "asc")
        elif self._sort[1] == "asc":
            self.sort_by(key, "desc")
        else:
            self.sort_by(key, None)

    # ==================================================================
    # Columns
    # ==================================================================
    @contextlib.contextmanager
    def silent_state(self):
        """Suppress ``stateChanged`` while applying several changes."""
        self._state_silent += 1
        try:
            yield
        finally:
            self._state_silent -= 1

    def _emit_state_changed(self):
        if self._state_silent:
            return
        self.stateChanged.emit(self.save_state())

    def _on_section_resized(self, logical: int, old: int, new: int):
        cdef = self._columns[logical] if 0 <= logical < len(self._columns) else None
        if cdef is None:
            return
        if new > 0:
            if new < cdef.min_width and not cdef.stretch:
                self._header.resizeSection(logical, cdef.min_width)
                return
            self._last_width[cdef.key] = new
        if self._header.user_dragging() and not self._state_silent:
            self._width_timer.start()

    def _on_section_moved(self, *_args):
        self._emit_state_changed()

    def column_visible(self, key: str) -> bool:
        return not self._header.isSectionHidden(self._col(key))

    def set_column_visible(self, key: str, visible: bool):
        """Show or hide a column (a column with ``hideable=False`` stays visible)."""
        col = self._col(key)
        cdef = self._columns[col]
        visible = bool(visible)
        if not visible and not cdef.hideable:
            log.debug("Column %r is not hideable", key)
            return
        if visible == (not self._header.isSectionHidden(col)):
            return
        self._header.setSectionHidden(col, not visible)
        self._header.relayout()
        self._relayout_summary()
        self._emit_state_changed()

    def show_all_columns(self):
        with self.silent_state():
            for cdef in self._columns:
                self.set_column_visible(cdef.key, True)
        self._emit_state_changed()

    def reset_columns(self, _emit: bool = True):
        """Back to the initial order, widths and visibility."""
        with self.silent_state():
            hdr = self._header
            for index, cdef in enumerate(self._columns):
                cur = hdr.visualIndex(index)
                if cur != index:
                    hdr.moveSection(cur, index)
            for index, cdef in enumerate(self._columns):
                hdr.setSectionResizeMode(
                    index, QHeaderView.ResizeMode.Stretch if cdef.stretch
                    else QHeaderView.ResizeMode.Interactive)
                if not cdef.stretch:
                    hdr.resizeSection(index, cdef.width)
                self._last_width[cdef.key] = cdef.width
                hdr.setSectionHidden(index, not (cdef.visible or not cdef.hideable))
            if self._columns:
                hdr.setMinimumSectionSize(min(c.min_width for c in self._columns))
        hdr.relayout()
        self._relayout_summary()
        if _emit:
            self._emit_state_changed()

    def move_column(self, key: str, visual_index: int):
        """Move a column to ``visual_index`` (0 = leftmost)."""
        col = self._col(key)
        target = max(0, min(int(visual_index), self._header.count() - 1))
        cur = self._header.visualIndex(col)
        if cur != target:
            self._header.moveSection(cur, target)

    def visual_order(self) -> List[str]:
        """Column keys from left to right (hidden columns included)."""
        return [self._columns[self._header.logicalIndex(v)].key
                for v in range(self._header.count())]

    def column_width(self, key: str) -> int:
        col = self._col(key)
        if self._header.isSectionHidden(col):
            return int(self._last_width.get(key, self._columns[col].width))
        return int(self._header.sectionSize(col))

    def set_column_width(self, key: str, width: int):
        col = self._col(key)
        cdef = self._columns[col]
        if cdef.stretch:
            return
        width = max(int(width), cdef.min_width)
        self._last_width[key] = width
        self._header.resizeSection(col, width)

    def column_counts(self) -> Tuple[int, int]:
        """``(visible, total)`` number of columns."""
        total = len(self._columns)
        hidden = sum(1 for i in range(total) if self._header.isSectionHidden(i))
        return total - hidden, total

    def _first_visible_logical(self) -> int:
        for v in range(self._header.count()):
            logical = self._header.logicalIndex(v)
            if not self._header.isSectionHidden(logical):
                return logical
        return 0

    def _visible_logicals(self) -> List[int]:
        out = []
        for v in range(self._header.count()):
            logical = self._header.logicalIndex(v)
            if not self._header.isSectionHidden(logical):
                out.append(logical)
        return out

    # -- header checkbox (select all) ----------------------------------------------
    def _header_check_state(self, col: int):
        marks = self._model.cache(col).sort
        n = len(marks)
        if n == 0:
            return Qt.CheckState.Unchecked
        total = sum(marks)
        if total == n:
            return Qt.CheckState.Checked
        return Qt.CheckState.Unchecked if total == 0 else Qt.CheckState.PartiallyChecked

    def _toggle_all_checked(self, col: int):
        """Mark every row of a checkbox column, or unmark them if all are marked."""
        state = self._header_check_state(col)
        self._model.set_all_checkbox(col, state != Qt.CheckState.Checked)
        self._header.viewport().update()

    # ==================================================================
    # Summary bar
    # ==================================================================
    def summary_enabled(self) -> bool:
        """True when the grid was created with ``summary=True``."""
        return self._summary_enabled

    def summary_visible(self) -> bool:
        return not self._summary_bar.isHidden()

    def set_summary_visible(self, visible: bool):
        visible = bool(visible)
        if visible == self.summary_visible():
            return
        self._summary_bar.setVisible(visible)
        if visible:
            self._update_summaries()
            self._relayout_summary()
        self._emit_state_changed()

    def summary_op(self, key: str) -> Optional[str]:
        return self._summary_ops.get(key)

    def set_summary(self, key: str, op: Optional[str]):
        """Set the summary operation of a column (``None`` clears it)."""
        col = self._col(key)
        if op is not None and op not in SUMMARY_OPS:
            raise ValueError(f"Unknown summary operation {op!r}")
        if op is not None and op not in allowed_ops(self._columns[col].type):
            log.warning("Summary %r is not available for column %r (%s)",
                        op, key, self._columns[col].type)
            return
        if op is None:
            self._summary_ops.pop(key, None)
        else:
            self._summary_ops[key] = op
        self._update_summaries()
        self._emit_state_changed()

    def summary_value(self, key: str) -> str:
        """Formatted value shown in the summary cell of ``key`` ("" if none)."""
        col = self._col(key)
        op = self._summary_ops.get(key)
        if not op:
            return ""
        return compute_summary(op, self._columns[col], self._model.cache(col),
                               self._proxy.source_rows(), self._model.rowCount(),
                               self._proxy.has_active_filters())

    def _update_summaries(self):
        if not hasattr(self, "_summary_bar") or self._summary_bar.isHidden():
            return
        for col, cdef in enumerate(self._columns):
            op = self._summary_ops.get(cdef.key)
            self._summary_bar.set_cell(col, op, self.summary_value(cdef.key) if op else "")
        self._relayout_summary()  # a cell may now run over its empty neighbours

    def _relayout_summary(self, *_args):
        if hasattr(self, "_summary_bar") and not self._summary_bar.isHidden():
            self._summary_bar.relayout(self._header, self._table.viewport())

    def build_summary_menu(self, key: str) -> QMenu:
        col = self._col(key)
        cdef = self._columns[col]
        return build_summary_menu(self, cdef.title, cdef.type, self._summary_ops.get(key),
                                  lambda op, k=key: self.set_summary(k, op))

    def _on_summary_cell_clicked(self, col: int):
        cell = self._summary_bar.cells[col]
        menu = self.build_summary_menu(self._columns[col].key)
        cell.set_active(True)
        menu.aboutToHide.connect(lambda: cell.set_active(False))
        menu.popup(cell.mapToGlobal(QPoint(0, -menu.sizeHint().height() - 4)))
        self._options_popup = menu

    # ==================================================================
    # Menus
    # ==================================================================
    def build_column_menu(self, col: int) -> ColumnMenu:
        """Right-click menu of a header section."""
        cdef = self._columns[col]
        order = self._sort[1] if self._sort and self._sort[0] == cdef.key else None
        menu = ColumnMenu(cdef.title, order, self.column_has_filter(col),
                          can_value_filter=cdef.type != "checkbox", tokens=self._tokens,
                          parent=self)
        if not self._sortable:
            for act in (menu.act_asc, menu.act_desc, menu.act_clear_sort):
                act.setEnabled(False)
        key = cdef.key
        menu.sortRequested.connect(lambda o, k=key: self.sort_by(k, o))
        menu.valueFilterRequested.connect(lambda c=col: self._open_value_filter(c))
        menu.clearFilterRequested.connect(lambda c=col: self.clear_column_filter(c))
        menu.exportRequested.connect(lambda: self.export_excel(save_dialog=True))
        menu.copyRequested.connect(lambda: self.copy_table())
        menu.columnsRequested.connect(self.show_columns_panel)
        return menu

    def _show_column_menu(self, col: int, global_pos: QPoint):
        menu = self.build_column_menu(col)
        self._options_popup = menu
        menu.popup(global_pos)

    def _options_anchor(self, width: int) -> QPoint:
        button = self._header.options_button
        return button.mapToGlobal(QPoint(button.width() - width, button.height() + 4))

    def show_options_menu(self):
        """Open the ▾ menu under the corner button."""
        menu = build_options_menu(self, self)
        self._options_popup = menu
        menu.popup(self._options_anchor(menu.sizeHint().width()))

    def show_columns_panel(self):
        """Open the "Columnas" panel (it replaces the options menu)."""
        panel = ColumnsPanel(self, self)
        panel.backRequested.connect(self.show_options_menu)
        self._options_popup = panel
        panel.adjustSize()
        panel.move(self._options_anchor(panel.sizeHint().width()))
        panel.show()
        return panel

    def build_columns_panel(self) -> ColumnsPanel:
        """A Columnas panel that is not shown (used by tests and screenshots)."""
        return ColumnsPanel(self, self)

    def build_options_menu(self) -> QMenu:
        return build_options_menu(self, self)

    # ==================================================================
    # Copy and export
    # ==================================================================
    def _cell_text(self, src: int, col: int) -> str:
        if col in self._model.checkbox_cols:
            return "Verdadero" if self._model.get_raw_value(src, col) else "Falso"
        return self._model.cache(col).display[src]

    def copy_table(self, only_visible: bool = True):
        """Copy headers and rows as TSV (displayed text) to the clipboard.

        Columns: visible ones, in visual order.  Rows: the filtered ones in
        the displayed order (``only_visible=True``) or all in source order.
        """
        cols = self._visible_logicals()
        lines = ["\t".join(self._columns[c].title for c in cols)]
        rows = self._proxy.source_rows() if only_visible else range(self._model.rowCount())
        for src in rows:
            lines.append("\t".join(self._cell_text(src, c) for c in cols))
        QGuiApplication.clipboard().setText("\n".join(lines))

    def export_excel(self, path: Optional[str] = None, save_dialog: bool = False,
                     open_file: bool = True) -> Optional[str]:
        """Export the current view to ``.xlsx``; returns the path or None."""
        if path is None or save_dialog:
            default_name = (self.windowTitle() or "PowerGrid").replace("/", "_") + ".xlsx"
            path, _ = QFileDialog.getSaveFileName(
                self, "Exportar a Excel", default_name, "Archivos Excel (*.xlsx)")
            if not path:
                return None
            if not path.lower().endswith(".xlsx"):
                path += ".xlsx"
        try:
            from ..features.excel_export import export_table_to_excel
            result = export_table_to_excel(self, path)
        except ImportError:
            QMessageBox.warning(
                self, "Exportar a Excel",
                "No se pudo exportar: falta la librería 'openpyxl'.\n"
                "Instálala con: pip install openpyxl")
            return None
        except Exception as exc:
            log.exception("Excel export failed")
            QMessageBox.critical(self, "Exportar a Excel",
                                 f"Error al generar el archivo Excel:\n{exc}")
            return None
        if result and open_file:
            from ..features.excel_export import open_excel_file
            open_excel_file(result)
        return result

    # ==================================================================
    # View state
    # ==================================================================
    def save_state(self) -> dict:
        """JSON-serializable view state (see ``core/view_state.py``)."""
        return view_state.save_state(self)

    def restore_state(self, state: dict):
        """Apply a saved state; unknown or malformed content is ignored."""
        view_state.restore_state(self, state)

    # ==================================================================
    # Events
    # ==================================================================
    def eventFilter(self, obj, event):
        if obj is self._table.viewport() and event.type() == QEvent.Type.Resize:
            self._header.relayout()
            self._relayout_summary()
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        super().showEvent(event)
        self._header.relayout()
        self._relayout_summary()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._relayout_summary()

    # ==================================================================
    # Data context menu and subtables
    # ==================================================================
    def _show_data_context_menu(self, pos):
        menu = self._build_data_context_menu(pos)
        if menu is not None and menu.actions():
            self._options_popup = menu
            menu.popup(self._table.viewport().mapToGlobal(pos))

    def _build_data_context_menu(self, pos) -> QMenu:
        """Context menu of the data area; subclasses may extend it."""
        menu = QMenu(self)
        idx = self._table.indexAt(pos)
        src = self._proxy.source_row(idx.row()) if idx.isValid() else -1
        if self._expandable and src >= 0:
            if self._current_sub_row == src and self._sub_open:
                menu.addAction("Ocultar detalle", lambda: self._toggle_subtable(src))
            else:
                menu.addAction("Mostrar detalle", lambda: self._toggle_subtable(src))
            menu.addSeparator()
        menu.addAction("Copiar", lambda: self._copy_row(src))
        return menu

    def _copy_row(self, src: int):
        if not 0 <= src < self._model.rowCount():
            return
        values = [self._cell_text(src, c) for c in self._visible_logicals()]
        QGuiApplication.clipboard().setText("\t".join(values))

    def set_expandable(self, value: bool):
        self._expandable = bool(value)
        if not value:
            self._close_subtable()
        else:
            self._ensure_sub_grid()

    def is_expandable(self) -> bool:
        return self._expandable

    def _toggle_subtable(self, source_row: int):
        """Show/hide the subtable of a source row.

        Preloaded mode (``set_subtable_data`` with data): rows come from the
        dictionary.  Lazy mode (a loader or no preloaded data): on expanding,
        the loader is called or ``subtableKeyRequested(key)`` is emitted and the
        host answers with ``load_subtable_data(rows, key)``.
        """
        if not self._expandable:
            return
        if self._current_sub_row == source_row and self._sub_open:
            self._close_subtable()
            return
        if self._sub_open:
            self._close_subtable()
        self._current_sub_row = source_row
        grid = self._ensure_sub_grid()

        lazy = self._sub_loader is not None or not self._subtable_data
        if lazy:
            grid.set_rows([])
            self._pending_sub_data = None
            self._pending_sub_key = None
            key = self._get_row_key(source_row)
            if self._sub_loader is not None:
                rows = self._sub_loader(key)
                if rows is not None:
                    grid.set_rows(rows)
            else:
                self.subtableKeyRequested.emit(key)
            if self._pending_sub_data is not None:
                grid.set_rows(self._pending_sub_data)
                self._pending_sub_data = None
                self._pending_sub_key = None
        else:
            grid.set_rows(self._subtable_data.get(source_row, []))
        if self._sub_title_label is not None:
            self._sub_title_label.setText(self._resolve_sub_title(source_row))
        self._sub_open = True
        self._sub_container.setVisible(True)

    def _close_subtable(self):
        """Close the subtable and, cascading, every nested one."""
        if self._sub_grid is not None:
            self._sub_grid._close_subtable()
        self._sub_open = False
        if self._sub_container is not None:
            self._sub_container.setVisible(False)

    def set_subtable_data(self, sub_data, sub_headers=None, title=None):
        """Set the subtable data per source row.

        ``sub_headers`` may be strings (text columns are created) or
        ``ColumnDef`` objects.  With ``sub_data`` of ``None`` (or ``{}``) only the
        headers are defined and the rows are requested lazily (see
        ``set_subtable_loader`` / ``subtableKeyRequested``).  Columns set with
        ``set_subtable_config`` take precedence.
        """
        self._subtable_data = sub_data or {}
        if title is not None:
            self._sub_title = title or None
        if self._sub_columns is None and sub_headers:
            if all(isinstance(h, ColumnDef) for h in sub_headers):
                self._sub_columns = list(sub_headers)
            else:
                self._sub_columns = [ColumnDef(str(h), width=120) for h in sub_headers]
        elif self._sub_columns is None and sub_data:
            first = next(iter(sub_data.values()), [])
            n = max((len(r) for r in first), default=0)
            self._sub_columns = [ColumnDef(f"col{i + 1}", title=f"Col {i + 1}", width=120)
                                 for i in range(n)]

    def set_subtable_config(self, columns, summary=False, filters=True, title=None, **kwargs):
        """Configure the subtable like a main grid.

        ``columns`` are its ``ColumnDef``; ``summary`` and ``filters`` as in
        ``PowerGrid``; ``kwargs`` are any other ``PowerGrid`` option
        (``editable``, ``zebra``, ...).
        """
        self._sub_columns = list(columns)
        if title is not None:
            self._sub_title = title or None
        self._sub_config = {"summary": summary, "filters": filters}
        self._sub_config.update(kwargs)

    def set_subtable_loader(self, callback):
        """Lazy loading: ``callback(key)`` returns the subtable rows (or None and
        the rows are sent later with ``load_subtable_data``).  ``None`` disables it."""
        self._sub_loader = callback

    def set_subtable_title(self, template):
        """Dynamic title: ``{KEY}`` is the parent row key, ``{Column}`` any parent
        column (by title or key, case-insensitive) shown with its format; or a
        callable receiving the parent row's list of values."""
        self._sub_title = template or None

    def sub_grid(self) -> "PowerGrid":
        """The nested grid of the subtable (created if needed)."""
        return self._ensure_sub_grid()

    def load_subtable_data(self, rows, key=None):
        """Load rows into the open subtable (lazy mode).

        A response whose ``key`` does not match the expanded row is ignored.
        """
        if key is not None and key != self._get_row_key(self._current_sub_row):
            return
        if self._sub_grid is not None and self._sub_open:
            self._sub_grid.set_rows(rows or [])
        else:
            self._pending_sub_data = rows or []
            self._pending_sub_key = key

    def _get_row_key(self, source_row):
        return self._model.row_key(source_row)

    def _get_title_values(self, source_row) -> Dict[str, Any]:
        key = self._get_row_key(source_row)
        values: Dict[str, Any] = {"key": key if key is not None else ""}
        if source_row is not None and 0 <= source_row < self._model.rowCount():
            for i, c in enumerate(self._columns):
                text = self._cell_text(source_row, i)
                values[c.title.lower()] = text
                values[c.key.lower()] = text
        return values

    def _resolve_sub_title(self, source_row) -> str:
        template = self._sub_title
        if not template:
            return "Detalle"
        if callable(template):
            result = template(list(self._model.row_values(source_row)))
            return str(result) if result is not None else "Detalle"
        values = self._get_title_values(source_row)
        return _TITLE_PATTERN.sub(
            lambda m: str(values.get(m.group(1).strip().lower(), "")), template)

    def _ensure_sub_grid(self) -> "PowerGrid":
        if self._sub_grid is None:
            cfg: Dict[str, Any] = {
                "filters": True, "summary": False, "sortable": self._sortable,
                "editable": self._editable, "zebra": self._zebra,
                "row_height": self._row_height, "debounce_ms": self._debounce_ms,
                "style": self._style_name, "tokens": dict(self._user_tokens),
                "context_menu": self._context_menu,
            }
            cfg.update(self._sub_config)
            self._sub_grid = PowerGrid(self._sub_columns or [], [], parent=self, **cfg)
            self._sub_container = QWidget()
            sub_lay = QVBoxLayout(self._sub_container)
            sub_lay.setContentsMargins(0, 0, 0, 0)
            sub_lay.setSpacing(0)
            bar = QWidget()
            bar.setObjectName("subTableBar")
            bar_lay = QHBoxLayout(bar)
            bar_lay.setContentsMargins(8, 2, 4, 2)
            title = QLabel("Detalle")
            title.setObjectName("subTableTitle")
            self._sub_title_label = title
            btn_close = QPushButton("✕")
            btn_close.setObjectName("subCloseButton")
            btn_close.setFixedSize(22, 22)
            btn_close.setToolTip("Cerrar detalle")
            btn_close.clicked.connect(self._close_subtable)
            bar_lay.addWidget(title)
            bar_lay.addStretch(1)
            bar_lay.addWidget(btn_close)
            sub_lay.addWidget(bar)
            sub_lay.addWidget(self._sub_grid, 1)
            self._sub_grid.setMinimumHeight(60)
            # Vertical policy "Ignored": lets the splitter shrink the panel.
            self._sub_grid.setSizePolicy(
                QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored))
            idx = self._splitter.indexOf(self._sub_slot)
            if idx >= 0:
                old = self._splitter.replaceWidget(idx, self._sub_container)
                if old is not None:
                    old.deleteLater()
            self._sub_container.setVisible(False)
        return self._sub_grid


# Alias kept for code that refers to the widget class by its 1.0 name.
PowerTableView = PowerGrid
