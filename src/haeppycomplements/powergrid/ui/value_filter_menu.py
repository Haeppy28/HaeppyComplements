"""Resizable selection popup with a shared list and calendar delegate."""
from PySide6.QtCore import Qt, QEvent, QSignalBlocker, QSize, QPoint, QDate, Signal, QRect
from PySide6.QtWidgets import (QAbstractItemView, QLineEdit, QListWidget, QListWidgetItem,
    QTreeWidget, QTreeWidgetItem, QStyledItemDelegate, QStyleOptionViewItem)
from ..core.formatting import MONTH_NAMES
from .icons import line_icon
from .filter_controls import FilterInput, Grip, tick as check_icon
from .menu_styles import Popup, label, themed, colors
from .header import TITLE_HEIGHT


class Checks(QStyledItemDelegate):
    def __init__(self, parent):
        super().__init__(parent)
        self.checks = []

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.features &= ~QStyleOptionViewItem.HasCheckIndicator
        state = index.data(Qt.CheckStateRole)
        opt.icon = self.checks[1 if state == Qt.Checked.value else 2 if state else 0]
        opt.features |= QStyleOptionViewItem.HasDecoration
        opt.decorationSize = QSize(16,16)
        from PySide6.QtWidgets import QStyle
        opt.widget.style().drawControl(QStyle.CE_ItemViewItem, opt, painter, opt.widget)

    def editorEvent(self, event, model, option, index):
        if event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
            state = Qt.Unchecked if index.data(Qt.CheckStateRole) == Qt.Checked.value else Qt.Checked
            return model.setData(index, state.value, Qt.CheckStateRole)
        return super().editorEvent(event, model, option, index)


def _iter_tree_leaves(item):
    """Iterate the leaf items (no children) of a QTreeWidgetItem."""
    for i in range(item.childCount()):
        child = item.child(i)
        if child.childCount():
            yield from _iter_tree_leaves(child)
        else:
            yield child


class ValueFilterMenu(Popup):
    """Excel-style "filter by values" popup of one column.

    Search box, "Seleccionar todo / Ninguno / Quitar filtro", a list of check
    boxes (or a Year -> Month -> Date tree for ``date`` columns) and
    "Aplicar / Cancelar".  The result is combined with the other filters using
    AND.
    """

    valueFilterChanged = Signal(int, list)   # col, checked values (Aplicar)
    clearFilterRequested = Signal(int)       # col: remove the value filter

    def __init__(self, col, col_name, values, parent=None, selected_values=None,
                 col_type="text", date_format=None):
        super().__init__(parent, "Filtrar por valores · "+col_name)
        self._col = col
        self._list = None
        self._tree = None
        self._col_type = col_type
        self._date_format = date_format or "dd/MM/yyyy"
        self._updating_tree = False
        # None = no filter (everything checked); a set (even empty) = current filter.
        self._selected = None if selected_values is None else set(str(v) for v in selected_values)
        self._all_values = list(values)

        self.setMaximumWidth(16777215)
        self.setMinimumWidth(256)
        self._search = FilterInput()
        self._search.setPlaceholderText("Buscar valores…")
        self._find_action = self._search.addAction(line_icon("find"), QLineEdit.LeadingPosition)
        self.box.addWidget(self._search)
        row = self.line()
        self.master = self.btn(row, "Seleccionar todo", self.toggle, "link")
        self.master.setIconSize(QSize(16,16))
        row.addStretch()
        self.count = label(row, "", "font:11px 'Segoe UI';color:@popup_count;")
        if col_type == "date":
            self.items = self._tree = QTreeWidget()
            self._tree.setHeaderHidden(True)
            self._tree.setIndentation(16)
            self._tree.setExpandsOnDoubleClick(False)
            self._build_date_tree()
            self._tree.itemChanged.connect(self._on_tree_item_changed)
        else:
            self.items = self._list = QListWidget()
            for value in self._all_values:
                item = QListWidgetItem(str(value), self._list)
                item.setCheckState(Qt.Checked if self._selected is None or value in self._selected else Qt.Unchecked)
        self.items.setItemDelegate(Checks(self.items))
        self.items.setSelectionMode(QAbstractItemView.NoSelection)
        self.items.setMinimumHeight(108)
        self.box.addWidget(self.items)
        self.buttons(self._clear_filter)
        self.footer.addSpacing(12)
        self._btn_clear = self.remove_button
        self._btn_clear.setEnabled(self._selected is not None)
        self.grip = Grip(self)
        self.grip.setFixedSize(18,18)
        self.grip.setToolTip("Arrastra para cambiar el tamaño")
        self._search.textChanged.connect(self._filter_values)
        self._search.textChanged.connect(self.refresh)
        self.items.itemChanged.connect(self.refresh)
        self.apply_palette()

    def apply_palette(self):
        super().apply_palette()
        tokens = colors(self)
        self._find_action.setIcon(line_icon("find", tokens["popup_find"]))
        if self._tree is not None:
            self._tree.setStyleSheet(themed(self, """QTreeWidget{border:0;background:@surface;color:@popup_text;font:13px 'Segoe UI';outline:none}
                QTreeWidget::item{height:27px;border-radius:4px}
                QTreeWidget::item:hover{background:@hover}"""))
        self.items.itemDelegate().checks = [check_icon(i, tokens) for i in range(3)]
        self.refresh()
        self.items.viewport().update()

    def sizeHint(self):
        return QSize(256,334 if self._tree is not None else 280)

    def preferred_size(self):
        return getattr(self.g, "_value_popup_size", self.sizeHint())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.grip.move(self.width()-21, self.height()-21)
        if self.isVisible() and self.g is not None:
            self.g._value_popup_size = self.size()

    def show_for_header(self, header, col):
        self.show_at(header.viewport().mapToGlobal(QPoint(header.sectionViewportPosition(col), TITLE_HEIGHT)))
        self._search.setFocus()

    def popup(self, pos):
        self.show_at(pos)

    def apply(self):
        self._apply_filter()

    def leaves(self):
        if self._tree is not None:
            yield from _iter_tree_leaves(self._tree.invisibleRootItem())
        else:
            for i in range(self._list.count()):
                yield self._list.item(i)

    def refresh(self, *args):
        if self._updating_tree:
            return
        total = visible = selected = 0
        for item in self.leaves():
            checked = (item.checkState(0) if self._tree is not None else item.checkState()) == Qt.Checked
            total += checked
            if not item.isHidden():
                visible += 1
                selected += checked
        self.all_visible = visible > 0 and selected == visible
        self.master.setIcon(self.items.itemDelegate().checks[1 if self.all_visible else 2 if selected else 0])
        self.master.setText("  Resultados" if self._search.text() else "  Seleccionar todo")
        self.count.setText(f"{total} de {len(self._all_values)}")

    def toggle(self):
        state = Qt.Unchecked if self.all_visible else Qt.Checked
        with QSignalBlocker(self.items):
            if self._tree is not None:
                self._set_tree_leaves_state(state, only_visible=True)
            else:
                for item in self.leaves():
                    if not item.isHidden():
                        item.setCheckState(state)
        self.refresh()

    def _apply_filter(self):
        self.valueFilterChanged.emit(self._col, self._collect_selected())
        self.close()

    def _clear_filter(self):
        self.clearFilterRequested.emit(self._col)
        self.close()

    def _collect_selected(self):
        """Checked values (visible and hidden by the search)."""
        if self._tree is not None:
            return [leaf.text(0)
                    for leaf in _iter_tree_leaves(self._tree.invisibleRootItem())
                    if leaf.checkState(0) == Qt.CheckState.Checked]
        if self._list is not None:
            return [self._list.item(i).text()
                    for i in range(self._list.count())
                    if self._list.item(i).checkState() == Qt.CheckState.Checked]
        return []

    def _filter_values(self, text):
        if self._tree is not None:
            self._filter_tree(text)
        elif self._list is not None:
            text = text.lower()
            for i in range(self._list.count()):
                self._list.item(i).setHidden(text not in self._list.item(i).text().lower())

    def _filter_tree(self, text):
        """Search over the date tree: hides branches without matches."""
        text = text.lower()
        root = self._tree.invisibleRootItem()
        for i in range(root.childCount()):
            year_item = root.child(i)
            year_any = text in year_item.text(0).lower()
            for j in range(year_item.childCount()):
                month_item = year_item.child(j)
                branch_match = text in year_item.text(0).lower() or text in month_item.text(0).lower()
                month_any = branch_match
                for k in range(month_item.childCount()):
                    date_item = month_item.child(k)
                    date_match = branch_match or text in date_item.text(0).lower()
                    date_item.setHidden(not date_match)
                    month_any = month_any or date_match
                month_item.setHidden(not month_any)
                month_item.setExpanded(month_any and text != "")
                year_any = year_any or month_any
            year_item.setHidden(not year_any)
            year_item.setExpanded(year_any and text != "")

    def _select_all(self):
        """Check only the VISIBLE values (according to the search)."""
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Checked, only_visible=True)
        else:
            for i in range(self._list.count()):
                item = self._list.item(i)
                if not item.isHidden():
                    item.setCheckState(Qt.CheckState.Checked)

    def _select_none(self):
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Unchecked, only_visible=False)
        else:
            for i in range(self._list.count()):
                self._list.item(i).setCheckState(Qt.CheckState.Unchecked)

    # --------------------------------------------------- date tree
    def _build_date_tree(self):
        """Year -> Month -> Date tree from the available values."""
        selected = self._selected
        groups = {}      # year -> month -> [date_str]
        ungrouped = []   # values that are not dates
        for v in self._all_values:
            d = QDate.fromString(str(v), self._date_format)
            if d.isValid():
                groups.setdefault(d.year(), {}).setdefault(d.month(), []).append(str(v))
            else:
                ungrouped.append(str(v))

        root = self._tree.invisibleRootItem()
        for year in sorted(groups):
            yitem = QTreeWidgetItem([str(year)])
            yitem.setFlags(yitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(yitem)
            for month in sorted(groups[year]):
                mitem = QTreeWidgetItem([MONTH_NAMES[month - 1].capitalize()])
                mitem.setFlags(mitem.flags() | Qt.ItemFlag.ItemIsUserCheckable
                               | Qt.ItemFlag.ItemIsAutoTristate)
                yitem.addChild(mitem)
                for date_str in groups[year][month]:
                    ditem = QTreeWidgetItem([date_str])
                    ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    ditem.setCheckState(
                        0, Qt.CheckState.Checked
                        if (selected is None or date_str in selected)
                        else Qt.CheckState.Unchecked)
                    mitem.addChild(ditem)
        if ungrouped:
            oitem = QTreeWidgetItem(["Otros"])
            oitem.setFlags(oitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(oitem)
            for v in ungrouped:
                ditem = QTreeWidgetItem([v])
                ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                ditem.setCheckState(
                    0, Qt.CheckState.Checked
                    if (selected is None or v in selected) else Qt.CheckState.Unchecked)
                oitem.addChild(ditem)
        self._recompute_all()
        # Collapsed by default: only the years show, months and dates open on demand.
        self._tree.expandToDepth(0)

    def _aggregate_children(self, item):
        states = [item.child(i).checkState(0) for i in range(item.childCount())]
        if not states:
            return item.checkState(0)
        if all(s == Qt.CheckState.Checked for s in states):
            return Qt.CheckState.Checked
        if all(s == Qt.CheckState.Unchecked for s in states):
            return Qt.CheckState.Unchecked
        return Qt.CheckState.PartiallyChecked

    def _recompute_all(self):
        self._updating_tree = True
        try:
            def recompute(item):
                for i in range(item.childCount()):
                    recompute(item.child(i))
                if item.childCount():
                    item.setCheckState(0, self._aggregate_children(item))
            recompute(self._tree.invisibleRootItem())
        finally:
            self._updating_tree = False

    def _set_tree_leaves_state(self, state, only_visible=False):
        self._updating_tree = True
        try:
            for leaf in _iter_tree_leaves(self._tree.invisibleRootItem()):
                if only_visible and leaf.isHidden():
                    continue
                leaf.setCheckState(0, state)
        finally:
            self._updating_tree = False
        self._recompute_all()

    def _on_tree_item_changed(self, item, column):
        """Propagate checks up and down the hierarchy."""
        if self._updating_tree:
            return
        state = item.checkState(0)
        self._updating_tree = True
        try:
            if item.childCount() and state in (Qt.CheckState.Checked, Qt.CheckState.Unchecked):
                for i in range(item.childCount()):
                    child = item.child(i)
                    for j in range(child.childCount()):
                        child.child(j).setCheckState(0, state)
                    child.setCheckState(0, state)
            parent = item.parent()
            while parent is not None:
                parent.setCheckState(0, self._aggregate_children(parent))
                parent = parent.parent()
        finally:
            self._updating_tree = False
