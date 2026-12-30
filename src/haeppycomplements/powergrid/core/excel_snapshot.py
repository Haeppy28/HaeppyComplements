"""Detach export state from widgets before any background work."""
from copy import copy, deepcopy
from types import SimpleNamespace

from .conditional_engine import ConditionalEngine
from .group_engine import GroupEngine
from .model import ColumnCache, TableModel
from .paging_query import criteria
from .theme import load_style


def calculation_error(*args):
    raise ValueError(str(args[-1]))


class ExcelSnapshot:
    _paging = None

    def __init__(self, grid, config):
        self.config = config
        self.tokens = grid.tokens() if config.use_theme else load_style("light")[1]
        self.columns = [copy(c) for c in grid._columns]
        self._key_index = dict(grid._key_index)
        self.keys = [k for k in grid.visual_order() if grid.column_visible(k)]
        if not self.keys:
            raise ValueError("No hay columnas visibles")
        self.widths = [grid.column_width(k) for k in self.keys]
        self.frozen = sum(grid.is_column_frozen(k) for k in self.keys)
        self.zebra = grid.zebra
        self.headers = deepcopy(grid._header_engine) if config.include_multilevel_headers else None
        self.calculations = dict(grid._calculations) if config.include_summary and grid.summary_visible() else {}
        self.summary = (dict(grid._summary_ops) if config.include_summary and grid.summary_visible() else {})
        self.grouping = grid.get_grouping() if config.include_groups and grid.is_grouped() else None
        self.overrides = grid._groups.overrides.copy() if self.grouping else {}
        self.rules = grid.get_rules() if config.include_conditional_formatting else []
        self.paging = grid.get_paging()
        self.query = criteria(grid)
        manager = grid._paging
        self.external = bool(config.scope == "filtered" and manager and manager.external)
        self.records = []
        self.pending = {}
        self.prepared = {}
        self.report_format_error = grid.formattingError.emit if self.external else None
        if self.external:
            model = grid.model
            if model.tracker.enabled:
                manager.edits.remember(model)
                self.key_col = model._key_col
                for key in model.tracker.originals:
                    values = model._extract(manager.edits.rows[key])
                    self.pending[key] = {self._key_index[k]: values[self._key_index[k]]
                                         for k in model.tracker.pending_columns(key)}
            return
        ids = grid.proxy.source_rows()
        if config.scope == "filtered" and manager and self.paging.mode != "none":
            ids = manager.all_rows
        self.records = [copy(grid.model.row_object(i)) for i in ids]
        # Snapshot the exact rendered values. Local callbacks may depend on UI state.
        for i, column in enumerate(self.columns):
            if column.custom_values:
                source = grid.model.cache(i)
                target = self.prepared[i] = ColumnCache()
                for field in ColumnCache.__slots__:
                    values = getattr(source, field)
                    setattr(target, field, [values[r] for r in ids])
        if self.grouping:
            self.group_order = deepcopy(grid._groups.order)

    def prepare(self):
        self.model = TableModel(self.columns)
        if self.report_format_error:
            self.model.formattingError.connect(self.report_format_error)
        self.model.set_rows(self.records, prepared=self.prepared)
        self.conditional = ConditionalEngine(self._key_index, calculation_error)
        self.conditional.install(self.rules)
        self.ids = range(len(self.records))
        self.groups = None
        if self.grouping:
            self.groupCalculationError = SimpleNamespace(emit=calculation_error)
            ids = self.ids
            self.proxy = SimpleNamespace(source_rows=lambda: ids)
            self.groups = GroupEngine(self)
            self.groups.config = self.grouping
            self.groups.overrides = self.overrides
            if self.external:
                self.groups.build()
            else:
                # PG-04 ranks groups against the unfiltered source, even on later pages.
                self.groups.order = self.group_order
                self.groups.full_members = {}
                self.groups._branch((), self.ids)
