from copy import copy
from PySide6.QtWidgets import QHeaderView


class Columns:
    def _configure_columns(self, columns, tree_column):
        columns = [copy(c) for c in columns]
        keys = [c.key for c in columns]
        if not columns or len(set(keys)) != len(keys):
            raise ValueError("Se requieren columnas con claves únicas")
        key = tree_column if tree_column is not None else keys[0]
        if key not in keys:
            raise KeyError(key)
        columns.insert(0, columns.pop(keys.index(key)))
        columns[0].hideable = False
        columns[0].visible = True
        self._hidden_widths = {}
        self.tree_column = key
        self._columns = columns
        self._index = {c.key:i for i,c in enumerate(columns)}

    def column_def(self, key):
        return self._columns[self._index[key]]

    def column_keys(self):
        return list(self._index)

    def visual_order(self):
        return [self._columns[self._header.logicalIndex(i)].key for i in range(len(self._columns))]

    def column_visible(self, key):
        return not self._header.isSectionHidden(self._index[key])

    def set_column_visible(self, key, visible):
        if not visible and not self.column_def(key).hideable:
            return
        if not visible and self.column_visible(key):
            self._hidden_widths[key] = self.column_width(key)
        self._header.setSectionHidden(self._index[key], not visible)
        if self.pinned:
            limit = self._header.visualIndex(self.pinned[-1])
            self._pin([c for c in self._visible_columns() if self._header.visualIndex(c) <= limit])
        self._header.relayout()
        self._align_summary()
        self._state_changed()

    def move_column(self, key, visual_index):
        col = self._index[key]
        if col:
            target = max(1, min(visual_index,len(self._columns)-1))
            self._header.moveSection(self._header.visualIndex(col), target)

    def column_width(self, key):
        return self._header.sectionSize(self._index[key])

    def set_column_width(self, key, width):
        col = self._index[key]
        self._header.setSectionResizeMode(col,QHeaderView.Interactive)
        self._header.resizeSection(col,max(width,self.column_def(key).min_width))

    def _is_stretched(self, key):
        return self._header.sectionResizeMode(self._index[key]) == QHeaderView.Stretch

    def _restore_width(self, key, width, stretch):
        if stretch:
            self._header.setSectionResizeMode(self._index[key], QHeaderView.Stretch)
        else:
            self.set_column_width(key, width)

    def show_all_columns(self):
        for key in self._index:
            self.set_column_visible(key,True)

    def reset_columns(self):
        h = self._header
        h.setMinimumSectionSize(min(c.min_width for c in self._columns))
        for i,c in enumerate(self._columns):
            h.moveSection(h.visualIndex(i),i)
            h.setSectionResizeMode(i,QHeaderView.Stretch if c.stretch else QHeaderView.Interactive)
            h.resizeSection(i,max(c.width,c.min_width))
            self.set_column_visible(c.key,c.visible or not c.hideable)
