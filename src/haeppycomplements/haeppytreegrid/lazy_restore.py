class Restore:
    def _continue_restore(self):
        state = self._lazy.restore
        if not state or self._lazy.delay.isActive():
            return
        for key in state["expanded"]:
            node = self.get_node(key)
            if node and node.branch:
                self.expand_node(key)
                if not node.children and self.has_more(key) and not self.is_loading(key):
                    self.load_children(key)
        for key,count in state.get("loaded",{}).items():
            node = self.get_node(key)
            if node and len(node.children)<count and self.has_more(key) and not self.is_loading(key):
                self.load_more(key)
        selected = state.get("selected")
        if self.get_node(selected):
            self.select_node(selected)
        self.set_checked_ids(state["checked"])
        if not self.loading_branches() and all(
                not self.get_node(key) or len(self.get_node(key).children)>=count or not self.has_more(key)
                for key,count in state.get("loaded",{}).items()):
            missing = set(state["expanded"]+state["checked"])
            if selected:
                missing.add(selected)
            for key in sorted(missing.difference(self.model.nodes)):
                self.stateRestoreWarning.emit(f"Nodo inexistente: {key}")
            self._lazy.restore = None
