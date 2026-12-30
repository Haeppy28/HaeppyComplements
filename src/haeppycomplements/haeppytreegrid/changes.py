from ..haeppytree.nodes import descendants
from .edit_types import CellChange


class Changes:
    def _changed_ids(self):
        return set(self._tracker.originals)

    def has_changes(self):
        return bool(self._tracker.count)

    def changed_nodes(self):
        return [self.model.nodes[k] for k in self._tracker.originals]

    def is_node_modified(self, id):
        return id in self._tracker.originals

    def is_cell_modified(self, id, key):
        return key in self._tracker.originals.get(id, {})

    def current_value(self, id, key):
        return self.model.cell(self.model.nodes[id], self._index[key])

    def original_value(self, id, key):
        row = self._tracker.originals.get(id, {})
        return row[key] if key in row else self.current_value(id, key)

    def get_changes(self):
        return [CellChange(id, key, value, self.current_value(id, key))
                for id, row in self._tracker.originals.items() for key, value in row.items()]

    def _dirty_state(self):
        ids = set(self._tracker.originals)
        branches = {p.id for id in ids for p in self.get_path(id)[:-1]}
        return ids, branches, self._tracker.count

    def _notify_dirty(self, before):
        after = self._dirty_state()
        for old, new, signal in zip(before[:2], after[:2], (self.nodeModified, self.branchModified)):
            for id in sorted(old ^ new):
                signal.emit(id, id in new)
        if before != after:
            self.changesChanged.emit(len(after[0]), after[2])

    def accept_changes(self):
        if not self.validate_all():
            return False
        before = self._dirty_state()
        ids = list(self._tracker.originals)
        for id in ids:
            self._tracker.forget(id)
        self._notify_dirty(before)
        self.view.viewport().update()
        if ids:
            self.changesAccepted.emit(ids)
        return True

    def revert_changes(self):
        self._revert(set(self._tracker.originals) | {k[0] for k in self._attempts})

    def revert_cell(self, id, key):
        self.column_def(key)
        self._revert({id}, key)

    def revert_node(self, id):
        self._revert({id})

    def revert_branch(self, id):
        self._revert({n.id for n in descendants(self.model.nodes[id])})

    def _revert(self, ids, column=None):
        before = self._dirty_state()
        changed = {}
        edits = []
        for id in ids:
            node = self.model.nodes[id]
            for key in self._tracker.pending_columns(id):
                if column is not None and key != column:
                    continue
                old = self.current_value(id, key)
                value = self.original_value(id, key)
                self._write(node, key, value)
                self._tracker.record(id, key, old, value)
                changed.setdefault(node, set()).add(key)
                edits.append((id, key, old, value))
        for pair in list(self._attempts):
            if pair[0] in ids and column in (None, pair[1]):
                del self._attempts[pair]
        self._sync_records(changed)
        for edit in edits:
            self.cellChanged.emit(*edit)
        self._notify_dirty(before)
        if changed:
            self.changesReverted.emit([n.id for n in changed])
