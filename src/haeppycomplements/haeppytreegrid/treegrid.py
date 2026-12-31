"""HaeppyTreeGrid: one hierarchical view with PowerGrid column controls."""
from PySide6.QtCore import Qt, Signal, QSignalBlocker, QEvent, QPoint, QTimer
from PySide6.QtWidgets import QAbstractItemView, QLabel
from ..haeppytree import HaeppyTree, TreeStyle, SearchMode
from ..haeppytree.search import fold
from ..haeppytree.nodes import index_nodes
from .lazy_manager import LazyAPI
from .excel_manager import ExcelManager
from .state import GridState
from .movements import Movements
from .conditional import Conditional
from .header_groups import HeaderGroups
from .frozen import FrozenColumns
from .progress import ProgressStyle
from .aggregation import Aggregation
from .clipboard import copy_visible
from .columns import Columns
from .delegate import GridDelegate
from .editing import Editing
from .filters import Filters
from .header import Header
from .menus import Menus
from .model import GridModel
from .sorting import Sorting
from .styles import apply_style
from .summary import Summaries, SummaryScope


class HaeppyTreeGrid(LazyAPI, ExcelManager, GridState, Movements, HaeppyTree, FrozenColumns, Conditional, HeaderGroups, Editing, Columns, Filters, Header, Sorting, Aggregation, Summaries, Menus):
    frozenColumnsChanged = Signal(list)
    loadRequested = Signal(object)
    loadStarted = Signal(object)
    loadFinished = Signal(object, object)
    loadFailed = Signal(object, str)
    loadCancelled = Signal(object)
    loadProgress = Signal(object, int, object)
    branchStateChanged = Signal(object, object)
    branchReleased = Signal(object)
    cacheChanged = Signal()
    memoryLimitReached = Signal(object)
    releaseBlocked = Signal(object)
    providerTotalsChanged = Signal(object)
    excelConfigChanged = Signal(object)
    exportStarted = Signal(str)
    exportProgress = Signal(int,int)
    exportFinished = Signal(str)
    exportBytesReady = Signal(bytes)
    exportWarning = Signal(str)
    exportFailed = Signal(str)
    exportCancelled = Signal()
    stateChanged = Signal()
    stateRestored = Signal()
    stateRestoreWarning = Signal(str)
    movesChanged = Signal(int)
    movesAccepted = Signal(list)
    movesReverted = Signal(list)
    movementAvailabilityChanged = Signal(bool)
    headerGroupClicked = Signal(object)
    headerGroupDoubleClicked = Signal(object)
    headerGroupContextRequested = Signal(object,QPoint)
    headerConfigChanged = Signal(object)
    headerLevelsChanged = Signal(int)
    rulesChanged = Signal()
    ruleEnabledChanged = Signal(str, bool)
    ruleEvaluationError = Signal(object, str, str)
    cellClicked = Signal(object,str,object)
    cellDoubleClicked = Signal(object,str,object)
    filtersChanged = Signal()
    sortChanged = Signal(str,object)
    summaryScopeChanged = Signal(object)
    reloadRequested = Signal()
    aggregationError = Signal(object,str,str)
    formattingError = Signal(object,str,str,str)
    checkableChanged = Signal(bool)
    cellChanged = Signal(str, str, object, object)
    nodeModified = Signal(str, bool)
    branchModified = Signal(str, bool)
    changesChanged = Signal(int, int)
    changesAccepted = Signal(list)
    changesReverted = Signal(list)
    validationFailed = Signal(object, object, object, str)
    validationCleared = Signal(object, object)
    errorsChanged = Signal(int)
    calculationError = Signal(object, str, str)
    model_type = GridModel
    delegate_type = GridDelegate

    def __init__(self, columns, parent=None, *, tree_column=None, nodes=None,
                 filters=True, summary=True, searchable=True, checkable=False,
                 sortable=True, style=None, editable=False, track_changes=False,
                 frozen_count=1, header_config=None, rules=(), drag_drop=False,
                 lazy_config=None, data_provider=None, tokens=None):
        self._init_editing(editable,track_changes)
        self._configure_columns(columns,tree_column)
        self._init_rules()
        self._progress = {}
        self._aggregations = {}
        self._sort = None
        self._sortable = sortable
        self._search_rows = set()
        self._filtered = []
        self._scope_rows = []
        self._navigation = None
        super().__init__(parent,searchable=searchable,checkable=checkable,
                         show_counts=False,style=style or TreeStyle(row_height=31))
        self.set_editable(editable)
        self.view.setItemDelegate(self.delegate_type(self.view))
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.view.setExpandsOnDoubleClick(False)
        self.view.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.layout().setSpacing(0)
        self._tree_style = self.theme
        self._user_tokens = dict(tokens or {})
        apply_style(self)
        self._init_summary(summary)
        self._init_header(filters)
        self._init_filters()
        self._empty = QLabel("Sin coincidencias. Prueba con otro filtro.",self.view.viewport())
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setStyleSheet("font-size:14px;color:%s;background:%s;" %
                                  (self._tokens["muted"], self._tokens["surface"]))
        self._empty.hide()
        self.view.viewport().installEventFilter(self)
        self.view.clicked.connect(lambda i:self._emit_cell(self.cellClicked,i))
        self.view.doubleClicked.connect(lambda i:self._emit_cell(self.cellDoubleClicked,i))
        self._init_frozen()
        self._init_moves(drag_drop)
        self._init_lazy(lazy_config,data_provider)
        self.set_header_config(header_config)
        self.set_rules(rules)
        self.set_nodes([] if nodes is None else nodes)

        self.set_frozen_count(frozen_count)
        self._init_state()
        if self._lazy.cfg.enabled and self._lazy.cfg.load_on_expand:
            for n in list(self.model.nodes.values()):
                if n.branch and n.expanded and not n.children:
                    QTimer.singleShot(0,self,lambda key=n.id:self.load_children(key))

    def set_progress_style(self, key, style):
        col = self._index[key]
        if style is None:
            self._progress.pop(col, None)
        elif not col or not isinstance(style, ProgressStyle):
            raise ValueError("Se requiere una columna de datos y ProgressStyle")
        else:
            self._progress[col] = style
        self.refresh_rules()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize and watched is self.view.viewport():
            self._empty.setGeometry(watched.rect())
            self.sync()
        return super().eventFilter(watched,event)

    def _emit_cell(self,signal,index):
        n = index.internalPointer()
        col = index.column()
        signal.emit(n,self._columns[col].key,self.model.cell(n,col))

    def tokens(self):
        return dict(self._tokens)

    def set_tokens(self, tokens):
        """Merge explicit color overrides and update both panes in place."""
        self._user_tokens.update(tokens or {})
        apply_style(self)

    def set_tree_style(self, style):
        """Apply a new tree style while retaining explicit grid tokens."""
        self._tree_style = style
        apply_style(self)

    def set_checkable(self,enabled):
        super().set_checkable(enabled)
        self._frozen_view.viewport().update()
        self.checkableChanged.emit(self.checks)

    def set_nodes(self,nodes):
        roots = list(nodes)
        indexed,_,_ = index_nodes(roots)
        for n in indexed.values():
            self._validate_data(n.data)
        before = self._dirty_state()
        if self._lazy.branches:
            self.cancel_all_loads()
            self._lazy.branches.clear()
            self._lazy.restore = None
            self.clear_cache()
            self._provider_totals.clear()
        self._navigation = None
        if self._moves:
            self._moves.clear()
            self.movesChanged.emit(0)
        self._tracker.originals.clear()
        self._tracker.count = 0
        self._attempts.clear()
        self._formula_errors.clear()
        super().set_nodes(roots)
        self._navigation = None
        self._refresh()
        self.validate_all()
        self._notify_dirty(before)

    @staticmethod
    def _validate_data(data):
        if data is not None and not isinstance(data,dict):
            raise TypeError("TreeNode.data debe ser un diccionario o None")

    def add_node(self,node,parent_id=None,position=None):
        for n in index_nodes([node])[0].values():
            self._validate_data(n.data)
        super().add_node(node,parent_id,position)

    def update_node(self,id,**changes):
        if "data" in changes:
            self._validate_data(changes["data"])
        super().update_node(id,**changes)

    def _reload(self):
        if self._lazy.cfg.enabled:
            self.cancel_all_loads()
            self.clear_cache()
        before = self._dirty_state()
        key = self.get_selected_node()
        self.model.load(self.model.roots)
        for id in list(self._tracker.originals):
            if self.get_node(id) not in self.model.positions:
                self._tracker.forget(id)
        for errors in (self._attempts,self._formula_errors):
            for pair in list(errors):
                if self.get_node(pair[0]) not in self.model.positions:
                    del errors[pair]
        self._refresh()
        self.validate_all()
        self._notify_dirty(before)
        if key in self._visible:
            self.view.setCurrentIndex(self.model.at(key))

    def search(self,text):
        with QSignalBlocker(self.input):
            self.input.setText(text)
        query = fold(text.strip())
        if not query and not self.query:
            return []
        self.query = query
        self._sync_drag()
        self._refresh()
        self.searchChanged.emit(text,self.get_matches())
        return self.get_matches()

    def _refresh(self):
        m = self.model
        current = self.get_selected_node()
        active = bool(self.query or m.proxy.has_active_filters())
        restoring = False
        if active and self._navigation is None:
            self._navigation = ([n.id for n in m.nodes.values() if n.expanded],current)
            self.before = self._navigation
        if not active and self._navigation is not None:
            expanded,current = self._navigation
            self._navigation = None
            self.before = None
            restoring = True

        self.matches,paths = self.engine.find(m,self.query) if self.query else ([],set())
        restrict = self.query and self.mode != SearchMode.HIGHLIGHT
        self._search_rows = {i for i,n in enumerate(m.records) if not restrict or n in paths}
        self._filtered = [i for i in m.proxy.source_rows() if i in self._search_rows]
        self._scope_rows = self._filtered if self._scope == SummaryScope.FILTERED else list(range(len(m.records)))
        self._consolidate(self._scope_rows)
        self._reorder()
        visible = {m.records[i] for i in self._filtered}
        if not m.proxy.has_active_filters():
            visible.update(paths if restrict else m.nodes.values())
        for n in reversed(list(m.nodes.values())):
            if n in visible and m.parents[n]:
                visible.add(m.parents[n])
        self._visible = visible
        for n in m.nodes.values():
            parent = m.at(m.parents[n])
            fixed = self._frozen_view
            if fixed.isRowHidden(m.rows[n],parent) != (n not in visible):
                fixed.setRowHidden(m.rows[n],parent,n not in visible)
            if self.view.isRowHidden(m.rows[n],parent) != (n not in visible):
                self.view.setRowHidden(m.rows[n],parent,n not in visible)
        if not restoring:
            expanded = [n.id for n in m.branch_rows if (active and n in visible) or n.expanded]
        if self.query:
            current = next((n for n in self.matches if n in visible),None)
        if current not in visible:
            current = None
        if self.get_selected_node() is not current:
            self.view.setCurrentIndex(m.at(current))
        applying = self._lazy.applying
        self._lazy.applying = True
        try:
            self._expand_ids(expanded)
        finally:
            self._lazy.applying = applying
        if self.query:
            self.view.scrollToTop()
        self._empty.setGeometry(self.view.viewport().rect())
        self._empty.setVisible(not visible and active)
        self._empty.raise_()
        self._frozen_view.viewport().update()
        self.sync()
        self._summarize()
        self.view.viewport().update()

    def _walk(self, expanded_only):
        stack = list(reversed(self.model.siblings(None)))
        while stack:
            node = stack.pop()
            if node in self._visible:
                yield node
                if node.branch and (not expanded_only or node.expanded):
                    stack.extend(reversed(self.model.siblings(node)))

    def visible_nodes(self):
        return list(self._walk(True))

    def filtered_leaves(self):
        return [n for n in self._walk(False) if not n.branch]

    def copy_table(self):
        copy_visible(self)
