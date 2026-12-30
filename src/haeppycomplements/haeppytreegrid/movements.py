from .move_tracker import MoveTracker


class Movements(MoveTracker):
    def _init_moves(self, enabled):
        self._moves = []
        self._available = False
        self.nodeMoved.connect(self._record_move)
        self.set_drag_drop(enabled)

    def set_drag_drop(self, enabled):
        self.movable = bool(enabled)
        self._sync_drag()

    def movement_available(self):
        return self.movable and not self.has_filters() and not self.sort_state()

    def _sync_drag(self, *_):
        active = self.movement_available()
        self.view.setDragEnabled(active)
        self._frozen_view.setDragEnabled(active)
        if active != self._available:
            self._available = active
            self.movementAvailabilityChanged.emit(active)

    def _plan_move(self,id,parent_id,position):
        if self._lazy.cfg.enabled and self.get_node(id) and self.get_node(parent_id):
            parent = self.get_parent(id)
            for key in (parent.id if parent else None,parent_id):
                if self.has_more(key) or self.is_loading(key):
                    return None,"La rama debe cargarse completamente antes de mover"
        return super()._plan_move(id,parent_id,position)

    def _shift(self, id, offset):
        node = self.get_node(id)
        parent = self.model.parents.get(node)
        if not parent:
            return False
        return self.move_node(id, parent.id, parent.children.index(node) + offset)

    def move_up(self, id):
        return self._shift(id, -1)

    def move_down(self, id):
        return self._shift(id, 1)
