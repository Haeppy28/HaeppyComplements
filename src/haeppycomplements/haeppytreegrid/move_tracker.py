from .move_types import NodeMove


class MoveTracker:
    def _record_move(self, node, old, start, dest, position):
        if self._lazy.cfg.enabled:
            self.clear_cache()
        self._moves.append(NodeMove(node.id, old.id, start, dest.id, position))
        self.movesChanged.emit(len(self._moves))

    def has_moves(self):
        return bool(self._moves)

    def get_moves(self):
        return self._moves.copy()

    def is_node_moved(self, id):
        return any(m.node_id == id for m in self._moves)

    def accept_moves(self):
        if self._moves:
            moves, self._moves = self._moves, []
            self.movesChanged.emit(0)
            self.movesAccepted.emit(moves)

    def undo_move(self):
        return self._undo(1)

    def revert_moves(self):
        return self._undo(len(self._moves))

    def _undo(self, count):
        if not self._moves or not self.movement_available():
            return False
        # Stage inverse operations before touching the live hierarchy.
        staged = {}
        moves = self._moves[-count:]
        for move in reversed(moves):
            node = self.get_node(move.node_id)
            src = self.get_node(move.new_parent_id)
            dest = self.get_node(move.old_parent_id)
            if not node or not src or not dest:
                return False
            for branch in (src, dest):
                if branch not in staged:
                    staged[branch] = branch.children.copy()
            if (move.new_position >= len(staged[src])
                    or staged[src][move.new_position] is not node):
                return False
            staged[src].pop(move.new_position)
            if move.old_position > len(staged[dest]):
                return False
            staged[dest].insert(move.old_position, node)
        for branch, children in staged.items():
            branch.children[:] = children
        del self._moves[-count:]
        self._reload()
        self.select_node(moves[0].node_id)
        self.movesChanged.emit(len(self._moves))
        self.movesReverted.emit(moves)
        return True
