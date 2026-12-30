from PySide6.QtWidgets import QAbstractItemView
from ..powergrid.core.change_tracker import ChangeTracker
from .changes import Changes
from .validation import Validation
from .calculations import Calculations


class Editing(Changes, Validation, Calculations):
    def _init_editing(self, editable, track_changes):
        self._tracker = ChangeTracker(track_changes)
        self._editable = bool(editable)
        self._formulas = {}
        self._validators = {}
        self._errors = {}
        self._formula_errors = {}
        self._attempts = {}

    def set_editable(self, enabled):
        self._editable = bool(enabled)
        triggers = QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
        self.view.setEditTriggers(triggers if enabled else QAbstractItemView.NoEditTriggers)
        if self._frozen_view is not None:
            self._frozen_view.setEditTriggers(self.view.editTriggers())

    def _can_edit(self, node, col):
        column = self._columns[col]
        if (not self._editable or not column.editable or not node.enabled or node.branch
                or column.is_key or column.key in self._formulas or node not in self.model.positions):
            return False
        if column.editable_if is None:
            return True
        try:
            return bool(column.editable_if(self.model.values.interpreted_row(self.model.positions[node])))
        except Exception:
            # An unavailable permission must not leave the editor enabled.
            return False

    def _write(self, node, key, value):
        if key == self.tree_column:
            node.text = value
        else:
            if node.data is None:
                node.data = {}
            node.data[key] = value

    def _sync_records(self, changed):
        model = self.model
        for node, keys in changed.items():
            self._calculate(node, keys)
        if changed:
            model.values.set_rows([model.record(n) for n in model.records])
            self._refresh()
            for node in changed:
                first = model.at(node)
                model.dataChanged.emit(first,first.siblingAtColumn(len(self._columns)-1))
        self.validate_all()

    def set_cell_value(self, id, key, raw):
        node = self.model.nodes[id]
        col = self._index[key]
        if not self._can_edit(node, col):
            return False
        old = self.current_value(id,key)
        value, error = self._check_cell(node, col, raw)
        pair = id,key
        if error:
            self._attempts[pair] = error
            self._publish_errors({**self._errors, pair:error})
            return False
        self._attempts.pop(pair,None)
        if value == old:
            self.validate_all()
            return True
        before = self._dirty_state()
        if self._lazy.cfg.enabled:
            self.clear_cache()
        self._write(node,key,value)
        self._tracker.record(id,key,old,value)
        self._sync_records({node:{key}})
        self.cellChanged.emit(id,key,old,value)
        self._notify_dirty(before)
        return True
