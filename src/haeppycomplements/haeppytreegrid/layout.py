from .state_validation import validate_layout


class Layout:
    def save_layout(self):
        keys = self.visual_order()
        return dict(columns=keys, hidden=[k for k in keys if not self.column_visible(k)],
                    stretch=[k for k in keys if self._is_stretched(k)],
                    widths={k:self.column_width(k) or self._hidden_widths.get(k,self.column_def(k).width)
                            for k in keys}, frozen=self.frozen_count())

    def restore_layout(self, layout):
        validate_layout(layout)
        keys = layout["columns"]
        order = [self.tree_column] + [k for k in keys if k in self._index and k != self.tree_column]
        order.extend(k for k in self.column_keys() if k not in order)
        self.unfreeze_columns()
        for i, key in enumerate(order):
            self.move_column(key, i)
            if key not in keys:
                continue
            self.set_column_visible(key, True)
            if key in layout["widths"]:
                self._restore_width(key, layout["widths"][key], key in layout.get("stretch", ()))
            if key in layout["hidden"]:
                self.set_column_visible(key, False)
        self.set_frozen_count(min(layout["frozen"], len(self._visible_columns())))
        for key in keys:
            if key not in self._index:
                self.stateRestoreWarning.emit(f"Columna inexistente: {key}")
        self._state_changed()
