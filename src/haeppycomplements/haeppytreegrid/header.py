from PySide6.QtCore import QTimer
from ..powergrid.ui.header import PowerHeader


class Header:
    def _init_header(self, filters):
        h = self._header = PowerHeader(self._columns,self.view)
        self.view.setHeader(h)
        self.view.setHeaderHidden(False)
        h.setFirstSectionMovable(False)
        h.setStretchLastSection(False)
        h.set_tokens(self._tokens)
        h.build_editors()
        h.headerHeightChanged.connect(self._resize_header)
        h.set_filters_visible(filters)
        self._resize_header()
        h.sortRequested.connect(self._sort_click)
        h.bind_filters(self)
        h.contextRequested.connect(self._column_menu)
        h.optionsClicked.connect(self.show_options_menu)
        h.sectionMoved.connect(self._moved)
        h.sectionResized.connect(self._resized)
        h.geometriesChanged.connect(self._align_summary)
        self.view.horizontalScrollBar().valueChanged.connect(h.relayout)
        self.view.horizontalScrollBar().valueChanged.connect(self._align_summary)
        self.reset_columns()
        QTimer.singleShot(0,self._align_summary)

    def _resize_header(self):
        self._header.setFixedHeight(self._header.header_height())
        self.view.updateGeometries()
        self._header.relayout()

    def _moved(self,col,old,new):
        if self.pinned and not self.updating:
            visible = self._visible_columns()[:len(self.pinned)]
            if set(visible) != set(self.pinned):
                self.updating = True
                self._header.moveSection(new,old)
                self.updating = False
                return
            if tuple(visible) != self.pinned:
                self._pin(visible)
        h = self._header
        if h.visualIndex(0)>0:
            h.moveSection(h.visualIndex(0),0)
        self._align_summary()

    def _resized(self,col,old,new):
        if 0 < new < self._columns[col].min_width and not self._columns[col].stretch:
            self._header.resizeSection(col,self._columns[col].min_width)
        self._align_summary()

    def filters_visible(self):
        return self._header.filters_visible()

    def set_filters_visible(self,visible):
        self._header.set_filters_visible(visible)
