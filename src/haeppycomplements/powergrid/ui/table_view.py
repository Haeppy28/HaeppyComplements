"""PowerGrid: the table widget (model + proxy + two-tier header + summary bar)."""

import contextlib
from copy import deepcopy
import weakref
from dataclasses import replace
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from PySide6.QtCore import QThread, Slot, QEvent, QPoint, QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QMenu,
    QMessageBox, QPushButton, QSizePolicy, QSplitter, QTableView, QVBoxLayout,
    QWidget,
)

from shiboken6 import isValid

from ..core import theme, view_state, view_serializer
from ..core.view_manager import ViewManager
from ..core.column_def import ColumnDef, SUMMARY_OPS
from ..core.conditional_engine import ConditionalEngine
from ..core.delegates import GridDelegate
from ..core.group_types import GroupConfig
from ..core.group_engine import GroupEngine, normalize
from ..core.group_proxy import GroupProxyModel
from ..core.filters import (
    INVALID_BETWEEN_TIP, OPERATOR_CODES, normalize_operator,
)
from ..core.edit_types import CellChange
from ..core.model import TableModel
from ..core.proxy import FilterProxyModel
from ..features.summaries import allowed_ops, compute_summary
from ..core.paging_manager import PagingManager
from ..core.paging_types import PagingConfig, PageInfo
from .paging_bar import PagingBar
from ..core.header_engine import HeaderEngine
from .header_bands import HeaderBands
from ..core.frozen_columns import freeze_limit
from .frozen_view import FrozenView
from .filter_menu import EMPTY_LABEL, ColumnMenu, ValueFilterMenu
from .header import PowerHeader
from ..core.excel_types import ExcelExportConfig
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

    frozen_width = 0

    def scrollTo(self, index, hint=QTableView.EnsureVisible):
        header = self.horizontalHeader()
        if not self.frozen_width or not index.isValid():
            return super().scrollTo(index, hint)
        bar = self.horizontalScrollBar()
        previous = bar.value()
        super().scrollTo(index, hint)
        if header.sectionPosition(index.column()) < self.frozen_width:
            bar.setValue(previous)
        else:
            x = header.sectionViewportPosition(index.column())
            if x < self.frozen_width:
                bar.setValue(bar.value() + x - self.frozen_width)

    def minimumSizeHint(self):
        # The scrollbar's leading margin must not constrain the host window.
        size = super().minimumSizeHint()
        size.setWidth(max(0, size.width() - self.frozen_width))
        return size

    def updateGeometries(self):
        super().updateGeometries()
        if self.frozen_width:
            self.horizontalScrollBar().setPageStep(max(1, self.viewport().width() - self.frozen_width))

    def refresh_geometry(self):
        self.updateGeometries()


from ..features.summary_calculations import CalculatedSummaries

class PowerGrid(CalculatedSummaries, QWidget):
    """Advanced table: filters in the header, summary bar, movable columns.

    See ``ColumnDef`` for the column options.  Rows may be dicts (by column
    key), objects (attribute named like the key) or sequences (by column
    position).
    """

    formattingError = Signal(object, str, str, str)
    cellChanged = Signal(object, str, object, object)
    rowModified = Signal(object, bool)
    changesChanged = Signal(int, int)
    validationFailed = Signal(object, str, object, str)
    validationCleared = Signal(object, str)
    errorsChanged = Signal(int)
    changesAccepted = Signal(object)
    changesReverted = Signal(object)
    rulesChanged = Signal()
    ruleEnabledChanged = Signal(str, bool)
    ruleEvaluationError = Signal(str, object, str)

    rowSelected = Signal(object)      # key of the current row, None if none
    rowActivated = Signal(object)     # double click or Enter/Return
    pageRequested = Signal(object)
    _excelDelivery = Signal(object)
    exportStarted = Signal(str)
    exportDataRequested = Signal(object)
    exportProgress = Signal(int, int)
    exportFinished = Signal(str)
    exportFailed = Signal(str)
    exportCancelled = Signal()
    pageLoaded = Signal(object)
    pageChanged = Signal(int)
    pageSizeChanged = Signal(int)
    pagingModeChanged = Signal(str)
    loadingChanged = Signal(bool)
    pageLoadFailed = Signal(object)
    requestCancelled = Signal(object)
    filterValuesRequested = Signal(object)
    cacheChanged = Signal(dict)
    endReached = Signal()
    _pageDelivery = Signal(object)
    _pageFailure = Signal(object)
    _valuesDelivery = Signal(object, object)
    headerConfigChanged = Signal(object)
    headerLevelsChanged = Signal(int)
    headerGroupClicked = Signal(object)
    headerGroupDoubleClicked = Signal(object)
    headerGroupContextRequested = Signal(object, QPoint)
    frozenColumnsChanged = Signal(list)
    groupingChanged = Signal(object)
    groupExpanded = Signal(object)
    groupCollapsed = Signal(object)
    groupClicked = Signal(object)
    groupDoubleClicked = Signal(object)
    groupsRefreshed = Signal()
    subtotalsChanged = Signal(object)
    groupCalculationError = Signal(object, str, str)
    viewsChanged = Signal()
    viewApplied = Signal(object)
    viewUpdated = Signal(dict)
    viewRenamed = Signal(object, str)
    viewRemoved = Signal(object)
    defaultViewChanged = Signal(object)
    viewDirtyChanged = Signal(bool)
    viewReset = Signal()
    viewError = Signal(object, str)
    filtersChanged = Signal()
    stateChanged = Signal(dict)       # column order/width/visibility, sort, summary...
    # Lazy subtables: asks the host for the rows of the expanded row's key.
    subtableKeyRequested = Signal(object)

    def __init__(self, columns, rows=None, parent=None, *, filters: bool = True,
                 summary: bool = False, sortable: bool = True, editable: bool = False,
                 zebra: bool = True, row_height: int = 30, debounce_ms: int = 250,
                 style: str = "light", tokens: Optional[Dict[str, str]] = None,
                 context_menu: bool = True, track_changes: bool = False,
                 validate_on_edit: bool = True, conditional_rules=None, grouping=None,
                 frozen_count: int = 0, freeze_menu: bool = True, header_config=None, paging=None, excel_config=None):
        super().__init__(parent)
        self._columns: List[ColumnDef] = list(columns or [])
        keys = [c.key for c in self._columns]
        if len(set(keys)) != len(keys):
            raise ValueError("Column keys must be unique")
        self._key_index = {k: i for i, k in enumerate(keys)}
        self._conditional = ConditionalEngine(self._key_index, self.ruleEvaluationError.emit)
        self._conditional.install(conditional_rules or ())
        self._groups = GroupEngine(self)
        self._frozen_view = None
        self._frozen = ()
        self._excel_job = None
        self._excel_config = None
        self._excelDelivery.connect(self.submit_export_result)
        if excel_config is not None:
            self.set_excel_config(excel_config)
        self._paging_config = PagingConfig()
        self._paging = self._paging_bar = None
        self._paging_empty = None
        self._external_values = {}
        self._pageDelivery.connect(self.set_page_result, Qt.QueuedConnection)
        self._pageFailure.connect(self.set_page_error, Qt.QueuedConnection)
        self._valuesDelivery.connect(self.set_filter_values, Qt.QueuedConnection)
        self._freeze_menu = freeze_menu
        self._header_engine = None
        self._header_bands = None
        self._freeze_busy = False
        self._group_proxy = None
        self._group_hidden = set()
        self._group_heights = set()
        self._group_busy = False
        self._group_functions = {}
        self._group_runtime = GroupConfig()
        self._level_runtime = {}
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
        self._calculations = {}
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

        self._build_ui(track_changes, validate_on_edit)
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
        if grouping is not None:
            self.set_grouping(grouping)
        self.set_frozen_count(frozen_count)
        if header_config is not None:
            self.set_header_config(header_config)
        if paging is not None:
            self.set_paging(paging)
        self._views = ViewManager(self)
        initial_layout = QTimer(self._summary_bar)
        initial_layout.setSingleShot(True)
        initial_layout.timeout.connect(self._relayout_summary)
        initial_layout.start(0)

    # ==================================================================
    # Construction
    # ==================================================================
    def _build_ui(self, track_changes, validate_on_edit):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._model = TableModel(self._columns, None, self, track_changes=track_changes,
                                 validate_on_edit=validate_on_edit)
        self._model.formattingError.connect(self.formattingError)
        self._model.cellChanged.connect(self.cellChanged)
        self._model.rowModified.connect(self.rowModified)
        self._model.changesChanged.connect(self.changesChanged)
        self._model.validationFailed.connect(self.validationFailed)
        self._model.validationCleared.connect(self.validationCleared)
        self._model.errorsChanged.connect(self.errorsChanged)
        self._model.changesAccepted.connect(self.changesAccepted)
        self._model.changesReverted.connect(self.changesReverted)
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
        owner = weakref.proxy(self)
        self._header.set_check_state_getter(lambda col: owner._header_check_state(col))
        self._header.build_editors()

        self._delegate = GridDelegate(lambda: owner._tokens, self._table, self._conditional)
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
        self._table_layout = QHBoxLayout()
        self._table_layout.addWidget(self._table)
        main_layout.addLayout(self._table_layout, 1)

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
        hdr.bind_filters(self)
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
        self._table.installEventFilter(self)
        self._summary_bar.cellClicked.connect(self._on_summary_cell_clicked)

        # Model / selection signals.
        self._proxy.refreshed.connect(self._on_proxy_refreshed)
        self._model.dataChanged.connect(self._on_data_edited)
        self._table.selectionModel().currentRowChanged.connect(self._selection_changed)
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

    def _style_empty_message(self):
        if self._paging_empty is not None:
            self._paging_empty.setStyleSheet(theme.render(
                "font-size:15px;color:@muted;background:transparent;", self._tokens))

    def _apply_style(self) -> bool:
        from ..core.control_palette import resolve
        from .menu_styles import refresh_controls
        defined = set()
        try:
            rules, base = theme.load_style(self._style_name, defined=defined)
        except (OSError, ValueError) as exc:
            log.warning("Cannot load style %r: %s", self._style_name, exc)
            if not self._tokens:  # first application: fall back to light
                rules, base = theme.load_style("light")
            else:
                return False
        tokens = resolve(base, self._user_tokens, defined)
        self._tokens = tokens
        # Render-only token: path of the check mark of checked menu items.
        render_tokens = dict(tokens)
        render_tokens.setdefault(
            "check_mark", theme.check_mark_path(tokens.get("accent_text", "#ffffff")))
        self.setStyleSheet(theme.render(rules, render_tokens))
        self._header.set_tokens(tokens)
        if self._paging_bar is not None:
            self._paging_bar.apply_tokens(tokens)
        if self._header_bands is not None:
            self._header_bands.update()
        self._sync_frozen()
        self._table.viewport().update()
        if hasattr(self, "_summary_bar"):
            self._update_summaries()
        self._style_empty_message()
        refresh_controls(self)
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
    @property
    def paging_bar(self):
        return self._paging_bar

    def set_paging(self, config):
        if not isinstance(config, PagingConfig):
            raise TypeError("Expected PagingConfig")
        if self._paging is None:
            if config.mode == "none":
                self._paging_config = config
                return
            self._paging_empty = QLabel("Sin resultados", self._table.viewport())
            self._paging_empty.setAlignment(Qt.AlignCenter)
            self._paging_empty.setAttribute(Qt.WA_TransparentForMouseEvents)
            self._style_empty_message()
            self._paging_empty.hide()
            self._paging_bar = PagingBar(self)
            self.layout().addWidget(self._paging_bar)
            self._paging = PagingManager(self)
        self._paging.configure(config)
        self._emit_state_changed()

    def get_paging(self):
        return self._paging_config

    def clear_paging(self):
        self.set_paging(PagingConfig())

    def set_page_size(self, size):
        self.set_paging(replace(self._paging_config, page_size=size))

    def set_paging_mode(self, mode):
        self.set_paging(replace(self._paging_config, mode=mode))

    def set_navigation_visible(self, visible):
        self.set_paging(replace(self._paging_config, show_navigation=bool(visible)))

    def set_summary_scope(self, scope):
        self.set_paging(replace(self._paging_config, summary_scope=scope))

    def page_info(self):
        if self._paging_config.mode != "none":
            return self._paging.info()
        n = self.visible_row_count()
        return PageInfo(1, self.page_size(), n, int(bool(n)), n, False, False, "none")

    def current_page(self):
        return self.page_info().page

    def page_size(self):
        return self._paging_config.page_size

    def total_pages(self):
        return self.page_info().total_pages

    def total_row_count(self):
        return self.page_info().total_rows

    def loaded_row_count(self):
        return self.page_info().loaded_rows

    def has_next_page(self):
        return self.page_info().has_more

    def has_previous_page(self):
        return self._paging_config.mode == "paged" and self.current_page() > 1

    def is_loading(self):
        return self.page_info().loading

    def first_page(self):
        return self.go_to_page(1)

    def previous_page(self):
        return self.go_to_page(self.current_page() - 1)

    def next_page(self):
        return self.has_next_page() and self.go_to_page(self.current_page() + 1)

    def last_page(self):
        return bool(self.total_pages() and self.go_to_page(self.total_pages()))

    def go_to_page(self, page):
        return bool(self._paging and self._paging.go(page))

    def load_more(self):
        return bool(self._paging and self._paging.lazy and self.next_page())

    def reload_page(self):
        if self._paging and self._paging.lazy:
            return self.reload_data()
        self.invalidate_page(self.current_page())
        return bool(self._paging and self._paging.go(self.current_page(), "reload", True))

    def reload_data(self):
        self.clear_page_cache()
        return bool(self._paging and self._paging.go(1, "reload", True))

    @Slot(object)
    def set_page_result(self, result):
        if QThread.currentThread() != self.thread():
            self._pageDelivery.emit(result)
            return
        return bool(self._paging and self._paging.result(result))

    @Slot(object)
    def set_page_error(self, error):
        if QThread.currentThread() != self.thread():
            self._pageFailure.emit(error)
            return
        return bool(self._paging and self._paging.fail(error))

    def retry_request(self):
        return bool(self._paging and self._paging.retry())

    def cancel_request(self):
        return bool(self._paging and self._paging.cancel())

    def clear_page_cache(self):
        if self._paging:
            self._paging.invalidate()

    def invalidate_page(self, page):
        if self._paging:
            self._paging.invalidate(page)

    def cache_info(self):
        return self._paging.cache.info() if self._paging else dict(
            enabled=False, pages=0, hits=0, misses=0, capacity=0)

    @Slot(object, object)
    def set_filter_values(self, request_id, values):
        if QThread.currentThread() != self.thread():
            self._valuesDelivery.emit(request_id, list(values))
            return
        req = self._paging.value_request if self._paging else None
        if not req or req.request_id != request_id:
            return False
        self._paging.value_request = None
        col = self._col(req.filter_column)
        self._external_values[col] = list(values)
        self._popup_values(col)
        return True

    def set_rows(self, rows):
        """Replace all rows (filters, sort and column layout are kept)."""
        if self._paging and self._paging.external:
            raise ValueError("Use set_page_result for external data")
        if self._paging:
            self._paging.page = 1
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
        return self._model.remove_row(self._table.model().source_row(idx.row()))

    # ==================================================================
    # Selection
    # ==================================================================
    def _current_key(self):
        idx = self._table.currentIndex()
        if not idx.isValid():
            return None
        return self._model.row_key(self._table.model().source_row(idx.row()))

    def _selection_changed(self, *_):
        self._check_selection_changed()

    def _check_selection_changed(self):
        if self._group_busy:
            return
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
        if self.is_grouped() and src in self._groups.row_paths:
            path = self._groups.row_paths[src]
            self._set_open([path[:i] for i in range(1, len(path) + 1)], True)
        model = self._table.model()
        prow = model.proxy_row(src)
        if prow < 0:
            return False
        idx = model.index(prow, self._first_visible_logical())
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
            src = index.model().source_row(index.row())
            if src >= 0:
                self.rowActivated.emit(self._model.row_key(src))

    def _on_proxy_refreshed(self):
        if self._paging and not self._paging.external:
            self._paging.render()
        if self.is_grouped():
            self.refresh_groups()
        self._update_summaries()
        self._check_selection_changed()

    # Grouped presentation. The original filter proxy remains the data API.
    def is_grouped(self):
        return bool(self._groups.config.levels)

    def get_grouping(self):
        return normalize(self._groups.config, self._model, self._key_index)

    def group_columns(self):
        return [level.column for level in self._groups.config.levels]

    def group_by(self, columns):
        levels = [columns] if isinstance(columns, str) else columns
        self.set_grouping(replace(self._groups.config, levels=levels))

    def clear_grouping(self):
        self.set_grouping(None)

    def register_subtotal(self, name, function):
        if not isinstance(name, str) or not name.strip() or not callable(function):
            raise ValueError("Expected a name and a subtotal function")
        # Keep previous local aliases valid for snapshots already in memory.
        self._group_functions = {name: function, **{
            k: v for k, v in self._group_functions.items() if k != name
        }}

    def set_grouping(self, config):
        self._configure_groups(config, {})

    def _configure_groups(self, config, overrides):
        config = normalize(config, self._model, self._key_index)
        if config.levels:
            self._group_runtime = config
            self._level_runtime.update({level.column: level for level in config.levels})
        self._groups.config = config
        self._groups.overrides = overrides
        with self.silent_state():
            for key in self._group_hidden:
                self.set_column_visible(key, True)
            self._group_hidden.clear()
            if not config.show_group_columns:
                for key in self.group_columns():
                    if self.column_visible(key) and self.column_def(key).hideable:
                        self._group_hidden.add(key)
                        self.set_column_visible(key, False)
            self.refresh_groups()
        self.groupingChanged.emit(self.get_grouping())
        self._emit_state_changed()

    def refresh_groups(self):
        # Preserve a selected record if an edit moves it into a closed group.
        old_row = self._table.currentIndex().row()
        source = self._table.model().source_row(old_row)
        previous = self._groups.row_paths.get(source)
        self._groups.build()
        current = self._groups.row_paths.get(source)
        if (previous and current and previous != current and not self._state_silent
                and self._last_key is not None and self._model.row_key(source) == self._last_key):
            for depth in range(1, len(current) + 1):
                self._groups.set_open(current[:depth], True)
        self._present_groups()

    def _present_groups(self):
        table = self._table
        key = self._last_key
        old = table.model()
        target = self._proxy
        self._group_busy = True
        try:
            if self.is_grouped():
                if self._group_proxy is None:
                    self._group_proxy = GroupProxyModel(self)
                target = self._group_proxy
                target.rebuild()
            if old is not target:
                state = self._header.saveState()
                selection = table.selectionModel()
                table.setModel(target)
                selection.deleteLater()
                table.selectionModel().currentRowChanged.connect(self._selection_changed)
                self._header.restoreState(state)
                self._header.relayout()
            heights = {}
            if self.is_grouped():
                for row, (kind, path) in enumerate(target.entries):
                    if kind != "data":
                        heights[row] = self._groups.style(len(path) - 1).height
            for row in self._group_heights - heights.keys():
                if row < target.rowCount():
                    table.setRowHeight(row, self._row_height)
            for row, height in heights.items():
                table.setRowHeight(row, height)
            self._group_heights = set(heights)
            if key is not None:
                src = self._model.find_row_by_key(key)
                row = target.proxy_row(src)
                if row >= 0:
                    table.setCurrentIndex(target.index(row, self._first_visible_logical()))
        finally:
            self._group_busy = False
        self._check_selection_changed()
        self._sync_frozen()
        self.groupsRefreshed.emit()

    def _set_open(self, paths, expanded):
        changed = []
        for path in paths:
            if self._groups.nodes[path].expanded != expanded:
                self._groups.set_open(path, expanded)
                changed.append(path)
        if changed:
            self._present_groups()
            signal = self.groupExpanded if expanded else self.groupCollapsed
            for path in changed:
                signal.emit(path)
            self._emit_state_changed()

    def expand_group(self, path):
        self._set_open([tuple(path)], True)

    def collapse_group(self, path):
        self._set_open([tuple(path)], False)

    def toggle_group(self, path):
        self._set_open([tuple(path)], not self.is_group_expanded(path))

    def expand_all_groups(self):
        self._set_open(list(self._groups.nodes), True)

    def collapse_all_groups(self):
        self._set_open(list(self._groups.nodes), False)

    def expand_level(self, level):
        self._set_open([p for p in self._groups.nodes if len(p) == level + 1], True)

    def collapse_level(self, level):
        self._set_open([p for p in self._groups.nodes if len(p) == level + 1], False)

    def is_group_expanded(self, path):
        return self._groups.nodes[tuple(path)].expanded

    def expanded_groups(self):
        return [p for p, node in self._groups.nodes.items() if node.expanded]

    def get_group(self, path):
        return self._groups.info(tuple(path))

    def get_groups(self):
        return self.group_children(())

    def group_children(self, path):
        return [self.get_group(p) for p in self._groups.children.get(tuple(path), ())]

    def group_rows(self, path):
        return [self._model.row_object(i) for i in self._groups.members[tuple(path)]]

    def group_row_count(self, path):
        return self._groups.nodes[tuple(path)].count

    def group_subtotals(self, path):
        return self.get_group(path).subtotals

    def group_subtotal(self, path, column):
        return self.group_subtotals(path)[column]

    def visible_detail_count(self):
        return len(self._group_proxy.positions) if self.is_grouped() else self.visible_row_count()

    def _change_subtotals(self, **changes):
        config = replace(self._groups.config, **changes)
        self._configure_groups(config, self._groups.overrides.copy())
        self.subtotalsChanged.emit(dict(config.subtotals))

    def set_subtotal(self, column, operation):
        self._change_subtotals(subtotals={**self._groups.config.subtotals, column: operation})

    def remove_subtotal(self, column):
        ops = self._groups.config.subtotals.copy()
        ops.pop(column, None)
        self._change_subtotals(subtotals=ops)

    def set_subtotals_visible(self, visible):
        self._change_subtotals(show_subtotals=bool(visible))

    def set_subtotal_position(self, position):
        self._change_subtotals(subtotal_position=position)

    def _source_index(self, key):
        row = self._model.find_row_by_key(key)
        if row < 0:
            raise KeyError(key)
        return row

    def has_changes(self):
        return bool(self._model.tracker.count)

    def changed_rows(self):
        return [self._model.pending_row(k)
                for k in self._model.tracker.originals]

    def changed_cells(self):
        return [(k, name) for k, cells in self._model.tracker.originals.items()
                for name in cells]

    def is_row_modified(self, key):
        return key in self._model.tracker.originals

    def is_cell_modified(self, key, column):
        return column in self._model.tracker.originals.get(key, {})

    def interpreted_value(self, key, column):
        """Parsed value of a loaded cell, or its source value for legacy columns."""
        return self._model.interpreted(self._source_index(key), self._col(column))

    def display_value(self, key, column):
        return self._cell_text(self._source_index(key), self._col(column))

    def sort_value(self, key, column):
        return self._model.cache(self._col(column)).sort[self._source_index(key)]

    def current_value(self, key, column):
        if self._paging and self._paging.external:
            return self._model._extract(self._model.pending_row(key))[self._col(column)]
        return self._model.get_raw_value(self._source_index(key), self._col(column))

    def original_value(self, key, column):
        if self.is_cell_modified(key, column):
            return self._model.tracker.originals[key][column]
        return self.current_value(key, column)

    def original_row(self, key):
        values = dict(zip(self.column_keys(), self._model._extract(self._model.pending_row(key))))
        values.update(self._model.tracker.originals.get(key, {}))
        return values

    def get_changes(self):
        return [CellChange(k, c, original, self.current_value(k, c))
                for k, cells in self._model.tracker.originals.items()
                for c, original in cells.items()]

    def accept_changes(self):
        self._model.accept(list(self._model.tracker.originals))

    def accept_row(self, key):
        if self.is_row_modified(key):
            self._model.accept([key])

    def revert_changes(self):
        self._model.clear_errors()
        self._model.revert(list(self._model.tracker.originals))

    def revert_row(self, key):
        self._model.pending_row(key)
        self._model.revert([key])

    def revert_cell(self, key, column):
        self._model.pending_row(key)
        self._col(column)
        self._model.revert([key], column)

    def validate_cell(self, key, column):
        return self._model.validate_cell(self._source_index(key), self._col(column))

    def _validate_rows(self, rows):
        valid = True
        for row in rows:
            for col in range(len(self._columns)):
                if not self._model.validate_cell(row, col):
                    valid = False
        return valid

    def validate_row(self, key):
        return self._validate_rows([self._source_index(key)])

    def validate_all(self):
        return self._validate_rows(range(self.row_count()))

    def has_errors(self):
        return bool(self._model.errors)

    def get_errors(self):
        return list(self._model.errors.values())

    def cell_error(self, key, column):
        return self._model.errors.get((key, column))

    def clear_errors(self):
        self._model.clear_errors()

    def _on_data_edited(self, top_left, bottom_right, *_args):
        self._update_summaries()
        if not self._conditional.by_column:
            return
        # Repaint dependent columns even if the edited column is hidden.
        if top_left.row() != bottom_right.row() or self._frozen:
            self.refresh_rules()
        else:
            row = self._table.model().proxy_row(top_left.row())
            if row >= 0:
                self._table.viewport().update(0, self._table.rowViewportPosition(row),
                                              self._table.viewport().width(), self._table.rowHeight(row))

    def get_rules(self):
        return list(self._conditional.rules.values())

    def get_rule(self, name):
        return self._conditional.rules[name]

    def set_rules(self, rules):
        previous = self._conditional.rules
        self._conditional.install(rules)
        self.refresh_rules()
        for name, rule in self._conditional.rules.items():
            if name in previous and previous[name].enabled != rule.enabled:
                self.ruleEnabledChanged.emit(name, rule.enabled)
        self.rulesChanged.emit()

    def add_rule(self, rule):
        self.set_rules([*self.get_rules(), rule])

    def remove_rule(self, name):
        self.get_rule(name)
        self.set_rules(r for r in self.get_rules() if r.name != name)

    def update_rule(self, name, **changes):
        updated = replace(self.get_rule(name), **changes)
        self.set_rules(updated if r.name == name else r for r in self.get_rules())

    def enable_rule(self, name):
        self.update_rule(name, enabled=True)

    def disable_rule(self, name):
        self.update_rule(name, enabled=False)

    def clear_rules(self):
        self.set_rules(())

    def refresh_rules(self):
        if self._frozen_view is not None:
            self._frozen_view.viewport().update()
        self._table.viewport().update()

    def matched_rules(self, key, column):
        """Return effective matches in priority order, respecting stop_if_true."""
        return list(self._conditional.matching(self._model, self._source_index(key),
                                              self._col(column)))

    def matching_rows(self, name, visible_only=True):
        """Evaluate one enabled rule independently of paint precedence."""
        rule = self.get_rule(name)
        rows = self._proxy.source_rows() if visible_only else range(self.row_count())
        return [self._model.row_object(i) for i in rows
                if self._conditional.matches(rule, self._model, i)]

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
        if self._paging and self._paging.external:
            return self._external_values.get(col, [])
        cache = self._model.cache(col)
        rows = self._proxy.visible_source_rows(ignore_col=col)
        seen: Dict[str, Any] = {}
        has_empty = False
        for r in rows:
            text = cache.display[r]
            if text == "":
                has_empty = True
            elif text not in seen:
                seen[text] = cache.sort[r]
        try:
            values = sorted((v for v in seen if seen[v] is not None), key=seen.__getitem__)
            values.extend(v for v in seen if seen[v] is None)
        except Exception as exc:
            self.formattingError.emit(None, self._columns[col].key, "sort_key", str(exc))
            values = sorted(seen)
        if has_empty:
            values.append(EMPTY_LABEL)
        return values

    def _has_value_filter(self, col):
        return self._proxy.get_value_filter(col) is not None

    def build_value_filter_menu(self, col: int) -> ValueFilterMenu:
        from ..core.proxy import matching_values
        if self._pending_filter_cols:
            self._filter_timer.stop()
            self._apply_pending_filters()
        cdef = self._columns[col]
        values = self._value_filter_values(col)
        remote = values if self._paging and self._paging.external else None
        selected = matching_values(self._proxy, col, EMPTY_LABEL, remote=remote)
        menu = ValueFilterMenu(
            col, cdef.title, values, self,
            selected_values=selected, col_type=cdef.type,
            date_format=cdef.effective_format if cdef.type == "date" else None)
        menu.valueFilterChanged.connect(self._on_value_filter)
        menu.clearFilterRequested.connect(self.clear_column_filter)
        return menu

    def _open_value_filter(self, col: int):
        if self._paging and self._paging.external:
            self._paging.value_query(self._columns[col].key)
            return
        self._popup_values(col)

    def _popup_values(self, col):
        menu = self.build_value_filter_menu(col)
        header = (self._frozen_view.horizontalHeader() if col in self._frozen else self._header)
        menu.show_for_header(header, col)
        self._options_popup = menu

    def _on_value_filter(self, col: int, selected_values):
        """Excel logic: all available values checked means no filter."""
        available = set(self._value_filter_values(col))
        chosen = set(selected_values)
        values = None if chosen == available else {"" if v == EMPTY_LABEL else v for v in chosen}
        with self._proxy.batch_refresh():
            if self._proxy.get_text_filter(col) is not None:
                editor = self._header.editor(col)
                if editor is not None:
                    editor.clear()
                self._manual_filters.pop(col, None)
                self._proxy.set_text_filter(col, "contains", "")
            self._proxy.set_value_filter(col, values)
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

    def set_header_config(self, config):
        engine = HeaderEngine(config, self._key_index) if config is not None else None
        if (engine.config if engine else None) == self.get_header_config():
            return
        old_levels = self.header_levels()
        if self._header_bands is None:
            self._header_bands = HeaderBands(self)
            self._table.parentWidget().layout().insertWidget(0, self._header_bands)
        self._header_engine = engine
        self._header_bands.configure(engine)
        self.headerConfigChanged.emit(self.get_header_config())
        if old_levels != self.header_levels():
            self.headerLevelsChanged.emit(self.header_levels())
        self._emit_state_changed()

    def get_header_config(self):
        return deepcopy(self._header_engine.config) if self._header_engine else None

    def clear_header_config(self):
        self.set_header_config(None)

    def _require_headers(self):
        if self._header_engine is None:
            raise ValueError("No header groups configured")
        return self._header_engine

    def set_header_levels(self, count):
        config = self._require_headers().config
        if type(count) is not int:
            raise ValueError("Expected an integer level count")
        self.set_header_config(replace(config, levels=count, visible=True))

    def _restore_header_preferences(self, prefs):
        engine = self._require_headers()
        self.set_header_config(replace(engine.config, visible=prefs["visible"],
                                       levels=min(engine.depth + 1, prefs["levels"])))

    def header_levels(self):
        if self._header_engine and self._header_engine.config.visible:
            return self._header_engine.config.levels
        return 1

    def set_header_groups_visible(self, visible):
        self.set_header_config(replace(self._require_headers().config, visible=visible))

    def header_groups_visible(self):
        return self.header_levels() > 1

    def get_header_group(self, key):
        return deepcopy(self._require_headers().groups[key])

    def header_path(self, column):
        self._col(column)
        return self._header_engine.paths.get(column, ()) if self._header_engine else ()

    def set_header_style(self, key, style):
        self.set_header_config(self._require_headers().changed_group(key, style=style))

    def set_header_title(self, key, title):
        self.set_header_config(self._require_headers().changed_group(key, title=title))

    def set_header_level_height(self, level, height):
        config = self._require_headers().config
        if type(level) is not int:
            raise ValueError("Expected an integer header level")
        self.set_header_config(replace(config, heights={**config.heights, level: height}))

    def frozen_columns(self):
        return [self._columns[i].key for i in self._frozen]

    def frozen_count(self):
        return len(self._frozen)

    def is_column_frozen(self, key):
        return self._col(key) in self._frozen

    def _freeze_limit(self, visible):
        if not self.isVisible():
            return max(0, len(visible) - 1)
        return freeze_limit([self._header.sectionSize(i) for i in visible],
                            self._table.viewport().width())

    def can_freeze_until(self, key):
        visible = self._visible_logicals()
        return self._key_index.get(key) in visible[:self._freeze_limit(visible)]

    def freeze_until(self, key):
        col = self._col(key)
        if not self.can_freeze_until(key):
            raise ValueError("The column is hidden or there is insufficient space")
        self.set_frozen_count(self._visible_logicals().index(col) + 1)

    def unfreeze_columns(self):
        self.set_frozen_count(0)

    def set_frozen_count(self, count):
        if type(count) is not int or count < 0:
            raise ValueError("frozen_count must be a non-negative integer")
        if count != len(self._frozen) and self._sync_frozen(count):
            self._emit_state_changed()

    def _sync_frozen(self, count=None):
        if self._freeze_busy or (not self._frozen and not count):
            return False
        self._freeze_busy = True
        previous = self._frozen
        try:
            visible = self._visible_logicals()
            count = len(previous) if count is None else count
            self._frozen = tuple(visible[:min(count, self._freeze_limit(visible))])
            if self._frozen and self._frozen_view is None:
                self._frozen_view = FrozenView(self)
            width = sum(self._header.sectionSize(i) for i in self._frozen)
            self._table_layout.setContentsMargins(2 if width else 0, 0, 0, 0)
            self._table.frozen_width = width
            scroll_parent = self._table.horizontalScrollBar().parentWidget()
            container = scroll_parent.layout()
            if container is not None:
                container.setContentsMargins(width, 0, 0, 0)
            if self._frozen_view is not None:
                self._frozen_view.sync(self._frozen)
            self._table.refresh_geometry()
            self._relayout_summary()
        finally:
            self._freeze_busy = False
        if previous != self._frozen:
            self.frozenColumnsChanged.emit(self.frozen_columns())
            if hasattr(self, "_views") and not self._state_silent:
                self._views.check_changes()
            return True
        return False

    def _emit_state_changed(self):
        if self._state_silent:
            return
        self._sync_frozen()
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
        if not self._state_silent:
            self._sync_frozen()
        if (self._header.user_dragging() or (self._frozen and
                self._frozen_view.horizontalHeader().user_dragging())) and not self._state_silent:
            self._width_timer.start()

    def _on_section_moved(self, col, old, new):
        if self._frozen and self._header.user_dragging() and not self._freeze_busy:
            if tuple(self._visible_logicals()[:len(self._frozen)]) != self._frozen:
                self._header.moveSection(new, old)
                return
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
        if not self._state_silent and hasattr(self, "_views"):
            self._views.check_changes()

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
        if self._frozen:
            self._frozen_view.horizontalHeader().viewport().update()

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
        self._calculations.pop(key, None)
        if op is None:
            self._summary_ops.pop(key, None)
        else:
            self._summary_ops[key] = op
        self._update_summaries()
        self._emit_state_changed()

    def summary_value(self, key: str) -> str:
        """Formatted value shown in the summary cell of ``key`` ("" if none)."""
        col = self._col(key)
        if key in self._calculations:
            return self._calculations[key].display(self.summary_raw_value(key))
        op = self._summary_ops.get(key)
        if not op:
            return ""
        if self._paging_config.mode != "none":
            from ..features.summaries import page_summary
            return page_summary(self, key, col, op)
        return compute_summary(op, self._columns[col], self._model.cache(col),
                               self._proxy.source_rows(), self._model.rowCount(),
                               self._proxy.has_active_filters())

    def _calculation_changed(self):
        self._update_summaries()
        self._emit_state_changed()

    def _raw_aggregate(self, key, op):
        from ..features.summaries import raw_summary
        col = self._col(key)
        manager = self._paging
        if manager and manager.config.summary_scope == "filtered":
            if manager.external:
                return manager.summaries.get(key)
            rows = manager.all_rows
        else:
            rows = self._proxy.source_rows()
        return raw_summary(op, self._columns[col], self._model.cache(col), rows)

    def _update_summaries(self):
        if self._proxy.batching:
            return
        if not hasattr(self, "_summary_bar") or self._summary_bar.isHidden():
            return
        self._summary_bar.set_scope(self._paging_config)
        for col, cdef in enumerate(self._columns):
            self._render_summary(col, cdef.key)
        self._relayout_summary()

    def _relayout_summary(self, *_args):
        if hasattr(self, "_summary_bar") and not self._summary_bar.isHidden():
            self._summary_bar.relayout(self._header, self._table.viewport(), self._frozen)

    def build_summary_menu(self, key: str) -> QMenu:
        col = self._col(key)
        cdef = self._columns[col]
        return self._calculation_menu(build_summary_menu(self, cdef.title, cdef.type, self._summary_ops.get(key),
                                  lambda op, k=key: self.set_summary(k, op)), key)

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
        menu.exportRequested.connect(self._export_menu)
        menu.copyRequested.connect(lambda: self.copy_table())
        menu.columnsRequested.connect(self.show_columns_panel)
        if self._freeze_menu:
            menu.add_freeze_actions(self.can_freeze_until(key), bool(self._frozen))
            menu.act_freeze.triggered.connect(lambda: self.freeze_until(key))
            menu.act_unfreeze.triggered.connect(self.unfreeze_columns)
        return clean(menu)

    def _show_column_menu(self, col: int, global_pos: QPoint):
        menu = self.build_column_menu(col)
        self._options_popup = menu
        menu.popup(global_pos)

    def _options_anchor(self, width: int) -> QPoint:
        button = self._header.options_button
        return button.mapToGlobal(QPoint(button.width() - width, button.height() + 4))

    def show_options_menu(self):
        """Open the ▾ menu under the corner button."""
        menu = self.build_options_menu()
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
        return clean(build_options_menu(self, self))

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

    def get_excel_config(self):
        return self._excel_config or ExcelExportConfig()

    def set_excel_config(self, config):
        if not isinstance(config, ExcelExportConfig):
            raise TypeError("Expected ExcelExportConfig")
        self._excel_config = config

    def has_excel_provider(self):
        return self.receivers("2exportDataRequested(PyObject)") > 0

    def _export_menu(self):
        config = self.get_excel_config()
        if self._excel_job:
            return False
        if ((config.scope == "filtered" and self._paging and self._paging.external)
                or self.model.rowCount() >= 2000):
            return self.export_excel_async(config=config)
        return self.export_excel(save_dialog=True, config=config)

    def _excel_path(self, path, save_dialog):
        if path is None or save_dialog:
            default = (self.windowTitle() or "PowerGrid").replace("/", "_") + ".xlsx"
            path, _ = QFileDialog.getSaveFileName(self, "Exportar a Excel", default, "Excel (*.xlsx)")
            if not path:
                return None
            if not path.lower().endswith(".xlsx"):
                path += ".xlsx"
        return str(path)

    def export_excel(self, path=None, save_dialog=False, open_file=None, *, config=None):
        """Synchronous local export. Plain calls preserve the original layout."""
        path = self._excel_path(path, save_dialog)
        if not path:
            return None
        config = config or self._excel_config
        if open_file is None:
            open_file = config.open_file if config else True
        self.exportStarted.emit(path)
        try:
            from ..features.excel_export import export_table_to_excel, open_excel_file
            result = export_table_to_excel(self, path, config)
        except Exception as exc:
            self.exportFailed.emit(str(exc))
            if save_dialog:
                QMessageBox.critical(self, "Exportar a Excel", str(exc))
            return None
        self.exportFinished.emit(result)
        if open_file:
            try:
                open_excel_file(result)
            except OSError as exc:
                self.exportFailed.emit(str(exc))
        return result

    def export_excel_async(self, path=None, *, config=None, open_file=None):
        from ..features.excel_manager import ExcelJob
        if self._excel_job:
            return False
        path = self._excel_path(path, False)
        if not path:
            return False
        config = config or self.get_excel_config()
        if open_file is not None:
            config = replace(config, open_file=open_file)
        self._excel_job = ExcelJob(self, path, config)
        self._excel_job.start()
        return True

    @Slot(object)
    def submit_export_result(self, result):
        if QThread.currentThread() != self.thread():
            self._excelDelivery.emit(result)
            return
        return bool(self._excel_job and self._excel_job.receive(result))

    def cancel_export(self):
        if self._excel_job:
            self._excel_job.cancel()

    # ==================================================================
    # View state
    # ==================================================================
    def save_state(self, include_filters=False) -> dict:
        """JSON-serializable view state (see ``core/view_state.py``)."""
        return view_state.save_state(self, include_filters)

    def restore_state(self, state: dict):
        """Apply a saved state; unknown or malformed content is ignored."""
        view_state.restore_state(self, state)
        self._views.check_changes()

    def _view_call(self, key, operation, *args):
        try:
            return operation(*args)
        except (TypeError, ValueError, KeyError) as exc:
            self.viewError.emit(key, str(exc))
            raise

    def create_view(self, name, default=False):
        """Return a detached draft. The host assigns the id before set_views."""
        return self._view_call(None, self._views.create, name, default)

    def set_views(self, views):
        self._view_call(None, self._views.load, views)

    def get_views(self):
        return [self._views.get(k) for k in self._views.items]

    def get_view(self, id):
        return self._view_call(id, self._views.get, id)

    def current_view_id(self):
        return self._views.active

    def current_view(self):
        key = self.current_view_id()
        return self.get_view(key) if key is not None else None

    def apply_view(self, id):
        self._view_call(id, self._views.apply, id)

    def update_view(self, id):
        return self._view_call(id, self._views.update, id)

    def rename_view(self, id, name):
        return self._view_call(id, self._views.rename, id, name)

    def remove_view(self, id):
        self._view_call(id, self._views.remove, id)

    def set_default_view(self, id):
        self._view_call(id, self._views.set_default, id)

    def apply_default_view(self):
        key = self._views.default_id()
        if key is not None:
            self.apply_view(key)
        else:
            self.reset_view()

    def reset_view(self):
        self._views.reset()

    def has_view_changes(self):
        self._views.check_changes()
        return self._views.dirty

    def revert_view(self):
        if self.current_view_id() is None:
            self.reset_view()
        else:
            self.apply_view(self.current_view_id())

    validate_view = staticmethod(view_serializer.validate_view)

    def view_to_json(self, view):
        key = view.get("id") if isinstance(view, dict) else None
        return self._view_call(key, view_serializer.view_to_json, view)

    def view_from_json(self, text):
        return self._view_call(None, view_serializer.view_from_json, text)

    # ==================================================================
    # Events
    # ==================================================================
    def eventFilter(self, obj, event):
        # The viewport can still emit events during table destruction.
        if not isValid(self._table):
            return False
        if (self._frozen and event.type() == QEvent.Type.KeyPress
                and obj in (self._table, self._frozen_view)
                and event.key() in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Tab, Qt.Key_Backtab)
                and obj.state() != QAbstractItemView.EditingState):
            current = obj.currentIndex()
            visible = self._visible_logicals()
            if current.column() in visible:
                pos = visible.index(current.column())
                step = 1 if event.key() in (Qt.Key_Right, Qt.Key_Tab) else -1
                target = pos + step
                row = current.row()
                if event.key() in (Qt.Key_Tab, Qt.Key_Backtab):
                    row += target // len(visible)
                    target %= len(visible)
                if 0 <= target < len(visible) and 0 <= row < obj.model().rowCount():
                    col = visible[target]
                    pane = self._frozen_view if col in self._frozen else self._table
                    pane.setFocus()
                    pane.setCurrentIndex(obj.model().index(row, col))
                    return True
        if ((obj is self._table.viewport() or
             (self._frozen_view is not None and obj is self._frozen_view.viewport()))
                and self.is_grouped()
                and event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
                and event.button() == Qt.MouseButton.LeftButton):
            idx = self._table.indexAt(event.position().toPoint())
            if idx.isValid():
                kind, path = self._group_proxy.entries[idx.row()]
                if kind != "data":
                    info = self.get_group(path)
                    if event.type() == QEvent.Type.MouseButtonDblClick:
                        self.groupDoubleClicked.emit(info)
                    else:
                        self.groupClicked.emit(info)
                        if kind == "header" and path in self._groups.nodes:
                            self.toggle_group(path)
                    return True
        if obj is self._table.viewport() and event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self._header.relayout()
            self._sync_frozen()
            self._relayout_summary()
        return super().eventFilter(obj, event)

    def showEvent(self, event):
        super().showEvent(event)
        if self._paging:
            self._paging.schedule_fill()
        self._sync_frozen()
        self._header.relayout()
        self._relayout_summary()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._paging_empty is not None:
            self._paging_empty.setGeometry(self._table.viewport().rect())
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
        src = self._table.model().source_row(idx.row()) if idx.isValid() else -1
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

from .menu_styles import clean
