class Sorting:
    def sort_by(self, key, order):
        if not self._sortable:
            return
        col = self._index[key]
        if order not in ("asc","desc",None):
            raise ValueError(order)
        self._sort = (key,order) if order else None
        self._sync_drag()
        self._header.set_sort(col if order else -1,order=="desc")
        self._refresh()
        self.sortChanged.emit(key,order)

    def sort_state(self):
        return self._sort

    def _sort_click(self, col):
        key = self._columns[col].key
        current = self._sort[1] if self._sort and self._sort[0]==key else None
        self.sort_by(key,{None:"asc","asc":"desc","desc":None}[current])

    def _reorder(self):
        m = self.model
        if self._lazy.cfg.enabled and self._lazy.cfg.remote_sort and not m.ordered:
            return
        if not self._sort and not m.ordered:
            return
        if self._sort:
            key,direction = self._sort
            col = self._index[key]
            def value(n):
                if n.branch:
                    return m.branches.cache(col).sort[m.branch_rows[n]]
                return m.values.cache(col).sort[m.positions[n]]
        ordered = {}
        for parent in [None]+list(m.branch_rows):
            items = parent.children if parent else m.roots
            if self._sort:
                try:
                    items = sorted(items,key=lambda n:(value(n) is not None,value(n)),
                                   reverse=direction=="desc")
                except TypeError as error:
                    self.formattingError.emit(None,key,"sort_key",str(error))
                    items = sorted(items,key=lambda n:str(value(n)),reverse=direction=="desc")
                ordered[parent] = items
        if ordered == m.ordered:
            return
        m.beginResetModel()
        m.ordered = ordered
        for parent in [None]+list(m.branch_rows):
            for row,n in enumerate(m.siblings(parent)):
                m.rows[n] = row
        m.endResetModel()
