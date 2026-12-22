import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QStyle

from haeppycomplements.powergrid import ColumnDef, GroupConfig, GroupInfo, GroupLevel, GroupStyle, PowerGrid


def make_grid():
    return PowerGrid([ColumnDef("city"), ColumnDef("amount", type="number")],
                     [["B", 9], ["A", 5], ["B", 3], [None, 1]])


def test_toggle_flat_and_grouped(qapp):
    g = make_grid()
    assert g.table_view.model() is g.proxy
    g.set_column_width("city", 183)
    g.move_column("city", 1)
    g.group_by("city")
    assert g.group_columns() == ["city"]
    assert g.visible_row_count() == g.visible_detail_count() == 4
    assert [n.value for n in g.get_groups()] == ["B", "A", None]
    assert g.group_rows(("B",)) == [["B", 9], ["B", 3]]
    assert g.group_row_count((None,)) == 1
    g.collapse_group(("B",))
    assert g.visible_detail_count() == 2 and g.visible_row_count() == 4
    g.toggle_group(("B",))
    assert g.is_group_expanded(("B",))
    g.collapse_all_groups()
    assert g.visible_detail_count() == 0 and g.expanded_groups() == []
    g.expand_all_groups()
    g.clear_grouping()
    assert g.table_view.model() is g.proxy and not g.is_grouped()
    assert g.column_width("city") == 183 and g.visual_order() == ["amount", "city"]


def test_group_headers_are_not_data(qapp):
    g = make_grid()
    g.group_by(["city"])
    proxy = g.table_view.model()
    header = proxy.index(0, 0)
    assert not header.flags() & (Qt.ItemIsEditable | Qt.ItemIsSelectable)
    assert not proxy.mapToSource(header).isValid()
    assert not proxy.setData(header, "x")
    assert proxy.mapFromSource(proxy.mapToSource(proxy.index(1, 0))) == proxy.index(1, 0)
    assert g.rows()[0] == ["B", 9]


def test_initial_hidden_columns_and_level_style(qapp):
    g = make_grid()
    level = GroupLevel("city", order="asc", style=GroupStyle(height=45), expanded=False)
    g.set_grouping(GroupConfig([level], show_group_columns=False))
    assert [n.value for n in g.get_groups()] == ["A", "B", None]
    assert not g.column_visible("city")
    assert g.visible_detail_count() == 0
    assert g.table_view.rowHeight(0) == 45
    g.clear_grouping()
    assert g.column_visible("city")


def test_icon_click_signals(qapp):
    g = make_grid()
    icon = qapp.style().standardIcon(QStyle.SP_ArrowRight)
    g.set_grouping(GroupConfig(["city"], expanded_icon=icon, collapsed_icon=icon))
    clicked, closed = [], []
    g.groupClicked.connect(clicked.append)
    g.groupCollapsed.connect(closed.append)
    g.resize(490, 320)
    g.show()
    qapp.processEvents()
    table = g.table_view
    table.viewport().grab()
    point = table.visualRect(table.model().index(0, 0)).center()
    QTest.mouseClick(table.viewport(), Qt.LeftButton, pos=point)
    assert isinstance(clicked[0], GroupInfo) and closed == [("B",)]
    assert g.visible_detail_count() == 2
    g.set_style("dark")
    table.viewport().grab()
    g.close()


def test_bad_configuration_does_not_replace_groups(qapp):
    g = make_grid()
    g.group_by("city")
    with pytest.raises(KeyError):
        g.group_by("absent")
    with pytest.raises(ValueError):
        g.group_by(["city", "city"])
    with pytest.raises(ValueError):
        g.set_subtotal("city", "sum")
    assert g.group_columns() == ["city"]
