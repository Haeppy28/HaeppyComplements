"""A fixed overlay sharing the table model, selection and filter editors."""
import weakref

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTableView, QWidget, QHeaderView

from ..core.delegates import GridDelegate
from .header import PowerHeader


class FrozenView(QTableView):
    def __init__(self, grid):
        table = grid.table_view
        super().__init__(table.parentWidget())
        self.grid = weakref.proxy(grid)
        self.busy = False
        self.setFrameShape(QTableView.NoFrame)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setAlternatingRowColors(table.alternatingRowColors())
        self.setSelectionBehavior(table.selectionBehavior())
        self.setSelectionMode(table.selectionMode())
        self.setEditTriggers(table.editTriggers())
        self.setVerticalScrollMode(table.verticalScrollMode())
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(grid._row_height)
        self.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        header = PowerHeader(grid._columns, self)
        self.setHorizontalHeader(header)
        header.options_button.hide()
        header.set_check_state_getter(grid._header_check_state)
        header.sortRequested.connect(grid._on_header_clicked)
        header.bind_filters(grid)
        header.contextRequested.connect(grid._show_column_menu)
        header.checkAllRequested.connect(grid._toggle_all_checked)
        header.headerHeightChanged.connect(self.updateGeometries)
        header.sectionResized.connect(self.resize_column)
        header.sectionMoved.connect(self.move_column)
        self.setItemDelegate(GridDelegate(lambda: self.grid._tokens, self, grid._conditional))
        self.activated.connect(grid._on_activated)
        self.viewport().installEventFilter(grid)
        self.installEventFilter(grid)
        if grid._context_menu:
            self.setContextMenuPolicy(Qt.CustomContextMenu)
            self.customContextMenuRequested.connect(grid._show_data_context_menu)
        self.verticalScrollBar().valueChanged.connect(self.scroll_main)
        table.verticalScrollBar().valueChanged.connect(self.verticalScrollBar().setValue)
        table.verticalHeader().sectionResized.connect(self.resize_row)
        self.line = QWidget(table.parentWidget())
        self.line.setObjectName("PowerGridFrozenDivider")
        self.line.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paint_band_divider(self, painter, height):
        painter.fillRect(self.line.x(), 0, self.line.width(), height,
                         QColor(self.grid._tokens.get("frozen_divider", "#6a9df6")))

    def restore_page_scroll(self, position):
        self.verticalScrollBar().setValue(position)
        self.viewport().update()

    def scroll_main(self, value):
        if not self.busy and self.isVisible():
            self.grid.table_view.verticalScrollBar().setValue(value)

    def resize_row(self, row, old, size):
        if size > 0 and self.model() is self.grid.table_view.model():
            self.setRowHeight(row, size)

    def resize_column(self, col, old, size):
        if not self.busy and size > 0:
            self.grid.header.resizeSection(col, size)

    def move_column(self, col, old, new):
        if not self.busy:
            self.grid.header.moveSection(old, new)

    def scrollTo(self, index, hint=QTableView.EnsureVisible):
        super().scrollTo(index, hint)
        self.horizontalScrollBar().setValue(0)

    def sync(self, frozen):
        if self.busy:
            return
        self.busy = True
        try:
            self._sync(frozen)
        finally:
            self.busy = False

    def _sync(self, frozen):
        grid = self.grid
        table, source = grid.table_view, grid.header
        header = self.horizontalHeader()
        source.set_frozen_header(header, frozen)
        if not frozen:
            self.hide()
            self.line.hide()
            return
        changed = self.model() is not table.model()
        if changed:
            self.setModel(table.model())
        if self.selectionModel() is not table.selectionModel():
            temp = self.selectionModel()
            self.setSelectionModel(table.selectionModel())
            if temp is not None and temp.parent() is self:
                temp.deleteLater()
        if changed:
            for row in grid._group_heights:
                self.setRowHeight(row, table.rowHeight(row))
        header.set_tokens(grid._tokens)
        header.set_filters_visible(source.filters_visible())
        header.set_sort(source._sort_col, source._sort_desc)
        header.setMinimumSectionSize(source.minimumSectionSize())
        for pos in range(source.count()):
            col = source.logicalIndex(pos)
            if header.visualIndex(col) != pos:
                header.moveSection(header.visualIndex(col), pos)
            header.setSectionHidden(col, col not in frozen)
            if col in frozen:
                header.resizeSection(col, source.sectionSize(col))
        width = sum(source.sectionSize(i) for i in frozen)
        x, y = 0, table.y()
        self.setGeometry(x, y, width, table.viewport().geometry().bottom() + 1)
        self.show()
        self.raise_()
        self.line.setGeometry(x + width, y, 2, table.height() + (
            grid._summary_bar.height() if grid.summary_visible() else 0))
        self.line.show()
        self.line.raise_()
        self.verticalScrollBar().setValue(table.verticalScrollBar().value())
        self.horizontalScrollBar().setValue(0)
        source.relayout()
        self.viewport().update()
