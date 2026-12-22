from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from haeppycomplements.powergrid import (
    ColumnDef, ConditionalRule, ConditionalStyle, GroupConfig, PowerGrid,
)


def table():
    return PowerGrid([ColumnDef("id", is_key=True), ColumnDef("region", editable=True),
                      ColumnDef("value", type="number", editable=True, minimum=0)],
                     [[10, "A", 4], [20, "B", 8]], editable=True, track_changes=True,
                     grouping=GroupConfig(["region"], subtotals={"value": "sum"}))


def test_edit_with_keyboard_and_revert(qapp):
    g = table()
    g.show()
    qapp.processEvents()
    view = g.table_view
    index = view.model().index(1, 1)
    view.setCurrentIndex(index)
    view.edit(index)
    qapp.processEvents()
    editor = next(e for e in view.viewport().findChildren(QLineEdit) if e.isVisible())
    editor.selectAll()
    QTest.keyClicks(editor, "B")
    QTest.keyClick(editor, Qt.Key_Return)
    QTest.qWait(50)
    assert len(g.get_groups()) == 1 and g.selected_key() == 10
    assert g.group_subtotal(("B",), "value") == 12
    assert g.original_value(10, "region") == "A"
    g.revert_changes()
    assert g.selected_key() == 10 and len(g.get_groups()) == 2
    assert g.group_subtotal(("B",), "value") == 8
    g.close()


def test_selection_deletion_and_subtable(qapp):
    g = table()
    g.sort_by("value", "desc")
    g.collapse_all_groups()
    assert g.select_key(20) and g.selected_key() == 20
    assert g.is_group_expanded(("B",))
    assert g.visible_detail_count() == 1
    g.set_expandable(True)
    model = g.table_view.model()
    point = g.table_view.visualRect(model.index(model.proxy_row(1), 0)).center()
    assert any(a.text() == "Mostrar detalle" for a in g._build_data_context_menu(point).actions())
    assert g.delete_selected_row()
    assert g.rows() == [[10, "A", 4]]
    g.add_row([30, "A", 6])
    assert g.group_subtotal(("A",), "value") == 10


def test_conditions_for_details_and_subtotals_are_separate(qapp):
    g = table()
    style = ConditionalStyle(background="#bb1122")
    rule = ConditionalRule("subtotal", "value", "gt", 6, style, target="subtotal")
    g.add_rule(rule)
    assert not g.matched_rules(20, "value")
    assert g._conditional.resolve(None, ("B",), 2, {"value": 8}) == style
    assert g._conditional.resolve(None, ("A",), 2, {"value": 4}) is None
    g.resize(500, 340)
    g.show()
    qapp.processEvents()
    view = g.table_view
    rect = view.visualRect(view.model().index(2, 2))
    assert view.viewport().grab().toImage().pixelColor(rect.x()+4, rect.y()+4).name() == "#bb1122"
    g.close()


def test_group_edit_validation_and_filter(qapp):
    g = table()
    model = g.table_view.model()
    assert not model.setData(model.index(1, 2), -10)
    assert g.has_errors() and g.group_subtotal(("A",), "value") == 4
    assert model.setData(model.index(1, 2), 10)
    assert not g.has_errors() and g.group_subtotal(("A",), "value") == 10
    g.set_filter("region", "eq", "B")
    assert g.visible_row_count() == 1 and g.changed_cells() == [(10, "value")]


def test_selected_detail_moves_into_folded_group(qapp):
    g = table()
    g.collapse_group(("B",))
    assert g.select_key(10)
    assert g.model.setData(g.model.index(0, 1), "B")
    assert g.selected_key() == 10
    assert g.is_group_expanded(("B",))


def test_grouped_widget_can_be_released(qapp):
    import gc
    import weakref
    g = table()
    g.show()
    qapp.processEvents()
    ref = weakref.ref(g)
    g.close()
    del g
    gc.collect()
    assert ref() is None


def test_editor_ignores_invalid_and_previous_model_indexes(qapp):
    from PySide6.QtCore import QEvent, QModelIndex
    from PySide6.QtWidgets import QStyleOptionViewItem

    grid = table()
    view = grid.table_view
    delegate = view.itemDelegate()
    option = QStyleOptionViewItem()
    event = QEvent(QEvent.Type.MouseButtonRelease)
    previous = view.model().index(1, 1)
    assert not delegate.editorEvent(event, view.model(), option, QModelIndex())
    assert delegate.createEditor(view, option, QModelIndex()) is None
    grid.clear_grouping()
    assert not delegate.editorEvent(event, view.model(), option, previous)
    assert not grid.has_changes()
