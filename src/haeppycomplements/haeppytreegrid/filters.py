from PySide6.QtCore import QTimer
from ..powergrid.core.filters import INVALID_BETWEEN_TIP, normalize_operator, OPERATOR_CODES
from ..powergrid.ui.filter_menu import ValueFilterMenu, EMPTY_LABEL


class Filters:
    def _init_filters(self):
        self._pending = set()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._apply_pending)
        self._header.filterChanged.connect(self._queue)
        self._header.filterApplied.connect(self._immediate)
        self._manual = {}

    def _queue(self,col):
        self._pending.add(col)
        self._timer.start(150)
        if self._lazy and self._lazy.cfg.enabled and self._lazy.cfg.remote_filters:
            self._lazy.changed()
        self._sync_drag()

    def _immediate(self,col):
        self._pending.add(col)
        self._apply_pending()

    def _apply_pending(self):
        self._timer.stop()
        for col in self._pending:
            ed = self._header.editor(col)
            if ed.combo is not None:
                self.model.proxy.set_checkbox_filter(col,ed.check_state())
            else:
                compiled = self.model.proxy.set_text_filter(col,ed.operator(),ed.text())
                ed.set_invalid(compiled.invalid,INVALID_BETWEEN_TIP)
        self._pending.clear()
        self._filters_changed()

    def _filters_changed(self):
        self._sync_drag()
        self._refresh()
        self.filtersChanged.emit()

    def set_filter(self,key,operator,text):
        col = self._index[key]
        op = normalize_operator(operator)
        if op not in OPERATOR_CODES:
            raise ValueError(operator)
        ed = self._header.editor(col)
        text = "" if text is None else str(text)
        if ed is None:
            self._manual[col] = (op,text)
            self.model.proxy.set_text_filter(col,op,text)
            self._filters_changed()
            return
        if ed.combo is None:
            ed.set_operator(op)
            ed.set_text(text)
        else:
            ed.set_check_state(text.lower() in ("1","true","sí","si","verdadero") if text else None)
        self._immediate(col)

    def filter_of(self,key):
        col = self._index[key]
        ed = self._header.editor(col)
        if ed is None:
            return self._manual.get(col,("",""))
        if ed.combo is not None:
            value = ed.check_state()
            return "eq", "" if value is None else str(value)
        return ed.operator(),ed.text()

    def clear_filters(self):
        self._timer.stop()
        self._pending.clear()
        self._manual.clear()
        for ed in self._header.editors().values():
            ed.clear()
        self.model.proxy.clear_all_filters()
        self.clear_search()
        self._filters_changed()

    def clear_column_filter(self,key):
        col = self._index[key]
        self._pending.discard(col)
        self._manual.pop(col,None)
        ed = self._header.editor(col)
        if ed is not None:
            ed.clear()
        self.model.proxy.clear_column_filters(col)
        self._filters_changed()

    def has_filters(self):
        return bool(self.query or self._pending or self.model.proxy.has_active_filters())

    def _choices(self,col):
        from .lazy_search import remote_choices
        if self._lazy.cfg.enabled and self._lazy.cfg.remote_filters:
            choices = remote_choices(self,col)
            if choices is not None:
                return list(choices)
        cache = self.model.values.cache(col)
        rows = self.model.proxy.visible_source_rows(ignore_col=col)
        values = {cache.display[i] or EMPTY_LABEL:cache.sort[i]
                  for i in rows if i in self._search_rows}
        try:
            return sorted(values,key=lambda v:(values[v] is None,values[v]))
        except TypeError:
            return sorted(values,key=str.casefold)

    def build_value_filter_menu(self,col):
        column = self._columns[col]
        selected = self.model.proxy.get_value_filter(col)
        if selected is not None:
            selected = {v or EMPTY_LABEL for v in selected}
        menu = ValueFilterMenu(col,column.title,self._choices(col),self,selected_values=selected,
                               col_type=column.type,date_format=column.effective_format)
        menu.valueFilterChanged.connect(self._value_filter)
        menu.clearFilterRequested.connect(lambda i:self._value_filter(i,None))
        return menu

    def _value_filter(self,col,selected):
        values = None
        if selected is not None and set(selected)!=set(self._choices(col)):
            values = {"" if v==EMPTY_LABEL else v for v in selected}
        self.model.proxy.set_value_filter(col,values)
        self._filters_changed()

    def _open_values(self,col):
        self._popup = self.build_value_filter_menu(col)
        self._popup.show_for_header(self._header,col)
