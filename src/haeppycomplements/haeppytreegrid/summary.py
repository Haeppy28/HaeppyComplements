from enum import Enum
from shiboken6 import isValid
from ..powergrid.features.summaries import compute_summary
from ..powergrid.ui.summary_bar import SummaryBar, build_summary_menu
from .aggregation import check_operation


class SummaryScope(Enum):
    FILTERED = "filtered"
    ALL = "all"
    LOADED = "all"
    PROVIDER = "provider"


from ..powergrid.features.summary_calculations import CalculatedSummaries

class Summaries(CalculatedSummaries):
    def _init_summary(self, enabled):
        self._calculations = {}
        self._summary_ops = {c.key:c.summary for c in self._columns}
        self._summary_bar = SummaryBar(len(self._columns),self)
        self.layout().addWidget(self._summary_bar)
        self._summary_bar.cellClicked.connect(self._pick_summary)
        self._summary_bar.setVisible(enabled)
        self._scope = SummaryScope.FILTERED

    def summary_visible(self):
        return not self._summary_bar.isHidden()

    def set_summary_visible(self, visible):
        self._summary_bar.setVisible(visible)
        self._state_changed()
        self._summarize()

    def set_summary_scope(self, scope):
        scope = SummaryScope(scope)
        if self._scope != scope:
            self._scope = scope
            self._refresh()
            self.summaryScopeChanged.emit(scope)

    def summary_scope(self):
        return self._scope

    def set_summary(self, key, op):
        check_operation(self.column_def(key),op)
        self._calculations.pop(key, None)
        self._summary_ops[key] = op
        self._state_changed()
        self._summarize()

    def summary_op(self, key):
        return self._summary_ops.get(key)

    def _calculation_changed(self):
        self._summarize()
        self._state_changed()

    def _raw_aggregate(self, key, op):
        from ..powergrid.features.summaries import raw_summary
        if self._scope == SummaryScope.PROVIDER:
            return self._provider_totals.get(None, {}).get(key)
        return raw_summary(op, self.column_def(key), self.model.values.cache(self._index[key]), self._scope_rows)

    def summary_value(self, key):
        if key in self._calculations:
            return self._calculations[key].display(self.summary_raw_value(key))
        op = self.summary_op(key)
        if not op:
            return ""
        if self._scope == SummaryScope.PROVIDER:
            from ..powergrid.core.formatting import format_number
            value = self._provider_totals.get(None,{}).get(key)
            if value is None:
                return "—"
            if isinstance(value,(float,int)):
                fmt = "#,##0" if op in ("count","distinct") else self.column_def(key).effective_format
                return format_number(value,fmt or "#,##0")
            return str(value)
        total = len(self.model.records)
        return compute_summary(op,self.column_def(key),self.model.values.cache(self._index[key]),
                               self._scope_rows,total,len(self._scope_rows)!=total)

    def _summarize(self):
        if self.summary_visible():
            for i,c in enumerate(self._columns):
                self._render_summary(i, c.key)
            self._align_summary()

    def _align_summary(self,*args):
        if isValid(self) and hasattr(self,"_summary_bar") and isValid(self._summary_bar) and self.summary_visible():
            self._summary_bar.relayout(self._header,self.view.viewport(),self.pinned)

    def build_summary_menu(self,key):
        c = self.column_def(key)
        return self._calculation_menu(build_summary_menu(self,c.title,c.type,self.summary_op(key),
                                  lambda op:self.set_summary(key,op)), key)

    def _pick_summary(self,col):
        menu = self.build_summary_menu(self._columns[col].key)
        cell = self._summary_bar.cells[col]
        menu.popup(cell.mapToGlobal(cell.rect().topLeft()))
        self._popup = menu
