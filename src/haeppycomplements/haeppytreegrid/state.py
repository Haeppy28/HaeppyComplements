from PySide6.QtCore import QTimer
from .layout import Layout
from .state_validation import validate


class GridState(Layout):
    _restoring = False
    _state_timer = None

    def _init_state(self):
        self._state_timer = QTimer(self)
        self._state_timer.setSingleShot(True)
        self._state_timer.timeout.connect(self.stateChanged.emit)
        for signal in (self._header.sectionMoved, self._header.sectionResized,
                       self._header.headerHeightChanged, self.filtersChanged,
                       self.selectionChanged, self.checkedNodesChanged, self.searchChanged,
                       self.frozenColumnsChanged, self.sortChanged, self.summaryScopeChanged,
                       self.view.expanded, self.view.collapsed):
            signal.connect(self._state_changed)
        self._initial_state = self.save_state()

    def _state_changed(self, *_):
        if self._state_timer is not None and not self._restoring:
            self._state_timer.start(0)

    def save_state(self):
        if self._pending:
            self._timer.stop()
            self._apply_pending()
        keys = self.column_keys()
        selected = self.get_selected_node()
        config = self.get_header_config()
        state = dict(self.save_layout(), version=2,
            levels=config.levels if config else 1, groups_visible=config.visible if config else False,
            sort=list(self._sort) if self._sort else None,
            filters={k:list(pair) for k in keys if (pair:=self.filter_of(k))[1]},
            values={k:sorted(v) for k in keys
                    if (v:=self.model.proxy.get_value_filter(self._index[k])) is not None},
            search=self.input.text(), filters_visible=self.filters_visible(),
            summary=self.summary_visible(), scope=self.summary_scope().value,
            operations={k:self.summary_op(k) for k in keys},
            expanded=[n.id for n in self.model.nodes.values() if n.branch and n.expanded],
            checked=self.get_checked_ids(), selected=selected.id if selected else None)
        if self._calculations:
            state["summary_calculations"] = self._save_calculations()

        if self._lazy.cfg.enabled:
            state["loaded"] = {n.id:len(n.children) for n in self.model.nodes.values()
                               if n.branch and n.expanded and n.children}
        return state

    def validate_state(self, state):
        try:
            validate(self, state)
        except (ValueError, TypeError):
            return False
        return True

    def reset_state(self):
        self.restore_state(self._initial_state)

    def _apply_preferences(self, s):
        self.sort_by(self.tree_column, None)
        self.restore_layout(s)
        referenced = set(s["operations"]) | set(s["filters"]) | set(s["values"])
        if s.get("sort"):
            referenced.add(s["sort"][0])
        for key in sorted(referenced.difference(self._index, s["columns"])):
            self.stateRestoreWarning.emit(f"Columna inexistente: {key}")
        for key, op in s["operations"].items():
            if key in self._index and op != self.summary_op(key):
                self.set_summary(key, op)
        self._restore_calculations(s.get("summary_calculations", {}))
        self.set_summary_scope(s["scope"])
        self.set_summary_visible(s["summary"])
        self.set_filters_visible(s["filters_visible"])
        maximum = self._header_engine.depth + 1 if self._header_engine else 1
        if s["levels"] > maximum:
            self.stateRestoreWarning.emit("Niveles de encabezado no disponibles")
        if self._header_engine:
            self.set_header_levels(min(maximum, s["levels"]))
            self.set_header_groups_visible(s["groups_visible"])
        order = s.get("sort")
        if order and order[0] in self._index:
            self.sort_by(*order)
        for key, pair in s["filters"].items():
            if key in self._index:
                self.set_filter(key, *pair)
        for key, values in s["values"].items():
            if key in self._index:
                self.model.proxy.set_value_filter(self._index[key], values)
        if s["values"]:
            self._filters_changed()
        self.search(s["search"])

    def restore_state(self, state):
        validate(self, state)
        self._restoring = True
        self._state_timer.stop()
        try:
            if state["version"] == 2:
                self.clear_filters()
                self._apply_preferences(state)
            else:
                self.clear_search()
            selected = state.get("selected")
            ids = set(state["expanded"] + state["checked"])
            if selected is not None:
                ids.add(selected)
            if self._lazy.cfg.enabled:
                self._lazy.restore = state
                ids.clear()
            for key in sorted(ids.difference(self.model.nodes)):
                self.stateRestoreWarning.emit(f"Nodo inexistente: {key}")
            self.set_checked_ids(state["checked"])
            node = self.get_node(selected)
            self.view.setCurrentIndex(self.model.at(node if node in self._visible else None))
            self._expand_ids(state["expanded"])
            self._sync_drag()
        finally:
            self._restoring = False
        if self._lazy.cfg.enabled:
            self._continue_restore()
        self.stateRestored.emit()
        self._state_changed()
