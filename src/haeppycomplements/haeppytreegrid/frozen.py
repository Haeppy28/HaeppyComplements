from .styles import FROZEN_DIVIDER
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QAbstractItemView
from ..powergrid.ui.header import PowerHeader
from .frozen_view import Frozen


class FrozenColumns:
    pinned = ()
    updating = False
    _frozen_view = None

    def _init_frozen(self):
        self.table_view = main = self.view
        self.header = h = self._header
        main.frozen_width = 0
        self._frozen_view = fixed = Frozen(self)
        fixed.setParent(main)
        fixed.setModel(self.model)
        fixed.setSelectionModel(main.selectionModel())
        fixed.setItemDelegate(self.delegate_type(fixed))
        fixed.setSelectionBehavior(QAbstractItemView.SelectRows)
        fixed.setExpandsOnDoubleClick(False)
        fixed.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        fixed.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        fixed.setStyleSheet(main.styleSheet())
        self.left = left = PowerHeader(self._columns,fixed)
        fixed.setHeader(left)
        fixed.setHeaderHidden(False)
        left.set_tokens(self.tokens())
        left.setStretchLastSection(False)
        left.setFirstSectionMovable(False)
        left.setMinimumSectionSize(h.minimumSectionSize())
        left.options_button.hide()
        left.sortRequested.connect(self._sort_click)
        left.bind_filters(self)
        left.contextRequested.connect(self._column_menu)
        left.sectionResized.connect(self.resize_left)
        left.sectionMoved.connect(self.move_left)
        self.divider = QFrame(main)
        self.divider.setStyleSheet(f"background:{FROZEN_DIVIDER};")
        from .lazy_scroll import near_end
        main.verticalScrollBar().valueChanged.connect(lambda _:near_end(self) if self._lazy else None)
        fixed.setDragEnabled(False)
        fixed.setEditTriggers(main.editTriggers())
        fixed.clicked.connect(lambda i:self._emit_cell(self.cellClicked,i))
        fixed.doubleClicked.connect(lambda i:self._emit_cell(self.cellDoubleClicked,i))
        main.expanded.connect(fixed.expand)
        main.collapsed.connect(fixed.collapse)
        for signal in (h.sectionResized,h.sectionMoved,h.geometriesChanged,h.headerHeightChanged,
                       self.filtersChanged,self.searchChanged,self.sortChanged):
            signal.connect(self.sync)
        fixed.expanded.connect(main.expand)
        fixed.collapsed.connect(main.collapse)
        fixed.verticalScrollBar().valueChanged.connect(main.verticalScrollBar().setValue)
        main.verticalScrollBar().valueChanged.connect(fixed.verticalScrollBar().setValue)

    def frozen_columns(self):
        return [self._columns[c].key for c in self.pinned]

    def frozen_count(self):
        return len(self.pinned)

    def is_column_frozen(self, key):
        return self._index[key] in self.pinned

    def _visible_columns(self):
        return [self._index[k] for k in self.visual_order() if self.column_visible(k)]

    def can_freeze_until(self, key):
        col = self._index[key]
        h = self.header
        return self.column_visible(key) and (col == 0 or
            h.sectionPosition(col) + h.sectionSize(col) <= self.width() - 140)

    def freeze_until(self, key):
        if not self.can_freeze_until(key):
            return False
        self.set_frozen_count(self._visible_columns().index(self._index[key])+1)
        return True

    def unfreeze_columns(self):
        self.set_frozen_count(0)

    def set_frozen_count(self, count):
        columns = self._visible_columns()
        if type(count) is not int or not 0 <= count <= len(columns):
            raise ValueError("Cantidad de columnas congeladas inválida")
        self._pin(columns[:count])

    def _pin(self, columns):
        changed = self.pinned != tuple(columns)
        self.pinned = tuple(columns)
        self.header.set_frozen_header(self.left, self.pinned)
        if changed:
            self.view.horizontalScrollBar().setValue(0)
        self.sync()
        if changed:
            self.frozenColumnsChanged.emit(self.frozen_columns())

    def resize_left(self,col,old,new):
        if not self.updating and new:
            self.header.resizeSection(col,new)

    def move_left(self,col,old,new):
        if not self.updating:
            self.header.moveSection(old,new)

    def sync(self,*args):
        if self.updating or self._frozen_view is None:
            return
        self.updating=True
        try:
            h, left = self.header,self.left
            main, fixed = self.view,self._frozen_view
            width = sum(h.sectionSize(c) for c in self.pinned)
            main.frozen_width = width
            fixed.setVisible(width>0)
            self.divider.setVisible(width>0)
            if width:
                left.set_filters_visible(h.filters_visible())
                left.setFixedHeight(h.header_height())
                order = self.sort_state()
                left.set_sort(self._index[order[0]] if order else -1,bool(order and order[1]=="desc"))
                for i in range(h.count()):
                    c = h.logicalIndex(i)
                    left.moveSection(left.visualIndex(c),i)
                    left.setSectionHidden(c,c not in self.pinned or h.isSectionHidden(c))
                    if c in self.pinned and not h.isSectionHidden(c):
                        left.resizeSection(c,h.sectionSize(c))
                bottom = main.viewport().geometry().bottom()+1
                if not self._empty.isHidden():
                    bottom = main.viewport().geometry().top()
                fixed.setGeometry(0,0,width,bottom)
                fixed.verticalScrollBar().setValue(main.verticalScrollBar().value())
                fixed.raise_()
                self.divider.setGeometry(width-2,0,2,fixed.height())
                self.divider.raise_()
            left.options_button.hide()
            h.relayout()
            if self._header_bands:
                self._header_bands.refresh()
            self._align_summary()
        finally:
            self.updating=False
