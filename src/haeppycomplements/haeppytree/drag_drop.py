class TreeDragDrop:
    validator = None

    def set_move_validator(self, validator):
        self.validator = validator

    def movement_available(self):
        return self.movable and not self.query

    def _plan_move(self, id, parent_id, position):
        node, dest = self.get_node(id), self.get_node(parent_id)
        if not node or not dest:
            return None, "Nodo o destino desconocido"
        old = self.model.parents[node]
        if not self.movement_available() or not old or not node.draggable or not node.enabled:
            return None, "Movimiento deshabilitado"
        if not dest.enabled or not dest.droppable or node in self.get_path(dest.id):
            return None, "Destino no permitido"
        limit = len(dest.children) - int(old is dest)
        if position is None:
            position = limit
        if type(position) is not int or not 0 <= position <= limit:
            return None, "Posición no válida"
        start = old.children.index(node)
        if old is dest and start == position:
            return None, None
        if self.validator:
            try:
                if not self.validator(node, dest, position):
                    return None, "Movimiento rechazado por la aplicación"
            except Exception as exc:
                return None, str(exc)
        return (node, old, start, dest, position), None

    def can_move_node(self, id, parent_id, position=None):
        return self._plan_move(id, parent_id, position)[0] is not None

    def move_node(self, id, parent_id, position=None):
        """Position is the final zero-based row under the destination."""
        plan, reason = self._plan_move(id, parent_id, position)
        if not plan:
            if reason is not None:
                self.moveRejected.emit(id, parent_id, position, reason)
            return False
        node, old, start, dest, position = plan
        old.children.pop(start)
        dest.children.insert(position, node)
        self._reload()
        self.select_node(id)
        self.nodeMoved.emit(node, old, start, dest, position)
        return True
