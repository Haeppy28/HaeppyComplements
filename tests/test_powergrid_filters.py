"""Value-filter popup: chained filters, buttons, Excel-like behaviour."""
from PySide6.QtCore import Qt

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui.filter_menu import ValueFilterMenu, _iter_tree_leaves


def _chained_grid():
    cols = [ColumnDef("code", "Codigo"),
            ColumnDef("val", "Valor", type="number", format="#,##0.00"),
            ColumnDef("date", "Fecha", type="date")]
    import datetime as dt
    rows = [["A", 10.0, dt.date(2025, 1, 1)], ["A", 20.0, dt.date(2025, 1, 2)],
            ["B", 30.0, dt.date(2025, 1, 3)], ["B", 40.0, dt.date(2025, 1, 4)]]
    return PowerGrid(cols, rows, debounce_ms=10)


def test_chained_value_filters(qapp):
    g = _chained_grid()
    proxy = g.proxy
    uv = g._value_filter_values

    assert uv(0) == ["A", "B"]
    assert proxy.visible_source_rows() == [0, 1, 2, 3]

    proxy.set_value_filter(0, {"A"})
    assert proxy.visible_source_rows() == [0, 1]
    assert uv(1) == ["10,00", "20,00"]
    assert uv(2) == ["01/01/2025", "02/01/2025"]
    assert uv(0) == ["A", "B"]          # a column ignores its own filter

    g.set_filter("val", "ge", "20")
    assert proxy.visible_source_rows() == [1]
    assert uv(2) == ["02/01/2025"]
    assert uv(0) == ["A", "B"]
    assert uv(1) == ["10,00", "20,00"]

    proxy.clear_all_filters()
    assert proxy.visible_source_rows() == [0, 1, 2, 3]


def test_popup_selected_values_and_no_residual(qapp):
    g = _chained_grid()
    proxy = g.proxy

    m = ValueFilterMenu(1, "Valor", ["10,00", "20,00", "30,00", "40,00"],
                        selected_values={"10,00", "20,00"})
    states = [m._list.item(i).checkState() for i in range(m._list.count())]
    assert states == [Qt.CheckState.Checked, Qt.CheckState.Checked,
                      Qt.CheckState.Unchecked, Qt.CheckState.Unchecked]

    m2 = ValueFilterMenu(1, "Valor", ["10,00", "20,00"])
    assert all(m2._list.item(i).checkState() == Qt.CheckState.Checked
               for i in range(m2._list.count()))

    proxy.set_value_filter(1, {"10,00"})
    assert proxy.get_value_filter(1) == {"10,00"}
    g._on_value_filter(1, ["10,00", "20,00", "30,00", "40,00"])   # all checked: no filter
    assert proxy.get_value_filter(1) is None
    assert 1 not in proxy._value_filters


def test_popup_reopens_with_previous_selection(qapp):
    g = _chained_grid()
    g.proxy.set_value_filter(0, {"A"})
    g.proxy.set_value_filter(1, {"10,00", "20,00"})
    m3 = g.build_value_filter_menu(2)
    leaves = [l.text(0) for l in _iter_tree_leaves(m3._tree.invisibleRootItem())]
    assert leaves == ["01/01/2025", "02/01/2025"]
    m4 = g.build_value_filter_menu(1)
    st = [m4._list.item(i).checkState() == Qt.CheckState.Checked
          for i in range(m4._list.count())]
    assert st == [True, True]


def test_buttons_select_all_apply_cancel(qapp):
    m = ValueFilterMenu(0, "C", ["a1", "a2", "b1", "b2"])
    assert m._list is not None and m._tree is None
    m._select_none()
    m._search.setText("b")
    visible = [m._list.item(i).text() for i in range(m._list.count())
               if not m._list.item(i).isHidden()]
    assert visible == ["b1", "b2"]
    m._select_all()                      # only the visible (searched) values
    states = {m._list.item(i).text(): m._list.item(i).checkState()
              for i in range(m._list.count())}
    assert states["b1"] == Qt.CheckState.Checked and states["b2"] == Qt.CheckState.Checked
    assert states["a1"] == Qt.CheckState.Unchecked and states["a2"] == Qt.CheckState.Unchecked
    m._search.clear()
    m._select_all()
    assert all(m._list.item(i).checkState() == Qt.CheckState.Checked
               for i in range(m._list.count()))

    emitted, closed = [], []
    m2 = ValueFilterMenu(0, "C", ["x", "y", "z"])
    m2.valueFilterChanged.connect(lambda col, sel: emitted.append((col, sel)))
    orig_close = m2.close

    def fake_close(*a, **k):
        closed.append(True)
        return orig_close(*a, **k)

    m2.close = fake_close
    m2._list.item(1).setCheckState(Qt.CheckState.Unchecked)
    m2._apply_filter()
    assert emitted == [(0, ["x", "z"])] and closed == [True]

    emitted2 = []
    m3 = ValueFilterMenu(0, "C", ["x", "y", "z"])
    m3.valueFilterChanged.connect(lambda col, sel: emitted2.append((col, sel)))
    m3._list.item(1).setCheckState(Qt.CheckState.Unchecked)
    m3.close()                           # Cancelar: nothing is applied
    assert emitted2 == []


def test_buttons_clear_filter(qapp):
    cleared = []
    m4 = ValueFilterMenu(0, "C", ["x", "y", "z"], selected_values={"x", "y"})
    assert m4._btn_clear.isEnabled()
    m4.clearFilterRequested.connect(lambda col: cleared.append(col))
    m4._clear_filter()
    assert cleared == [0]
    assert not ValueFilterMenu(0, "C", ["x"])._btn_clear.isEnabled()


def test_buttons_apply_none_and_all_available(qapp):
    g = PowerGrid([ColumnDef("a", "A")], [["x"], ["y"], ["z"]])
    m6 = g.build_value_filter_menu(0)
    m6._select_none()
    m6._apply_filter()
    assert g.proxy.rowCount() == 0

    g2 = PowerGrid([ColumnDef("c", "Codigo"), ColumnDef("v", "Valor", type="number")],
                   [["A", 10.0], ["A", 20.0], ["B", 30.0], ["B", 40.0]])
    g2.proxy.set_value_filter(0, {"A"})
    avail = set(g2._value_filter_values(1))
    assert avail == {"10,00", "20,00"}
    g2._on_value_filter(1, list(avail))
    assert g2.proxy.get_value_filter(1) is None
    assert g2.proxy.rowCount() == 2
