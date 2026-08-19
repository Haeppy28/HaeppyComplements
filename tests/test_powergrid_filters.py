"""Tests de filtros de PowerGrid: encadenados, botones del popup y arbol de fechas."""
from PySide6.QtCore import Qt, QPoint

from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef
from haeppycomplements.powergrid.ui.filter_menu import (
    HeaderContextMenu, _iter_tree_leaves,
)


def _chained_grid():
    cols = [ColumnDef("Codigo", type="text"),
            ColumnDef("Valor", type="number", format="#,##0.00"),
            ColumnDef("Fecha", type="date", format="dd/MM/yyyy")]
    data = [["A", 10.0, "01/01/2025"], ["A", 20.0, "02/01/2025"],
            ["B", 30.0, "03/01/2025"], ["B", 40.0, "04/01/2025"]]
    g = setup_table(columns=cols, data=data, filters=True, filter_type="both")
    g._header.set_table(g)
    return g


def test_chained_value_filters(qapp):
    g = _chained_grid()
    proxy = g._proxy
    uv = g._header._get_unique_values

    assert uv(0) == ["A", "B"]
    assert proxy.visible_source_rows() == [0, 1, 2, 3]

    proxy.set_value_filter(0, {"A"})
    assert proxy.visible_source_rows() == [0, 1]
    assert uv(1) == ["10.00", "20.00"]
    assert uv(2) == ["01/01/2025", "02/01/2025"]
    assert uv(0) == ["A", "B"]  # la columna ignora su propio filtro

    proxy.set_text_filter(1, ">=", "20")
    assert proxy.visible_source_rows() == [1]
    assert uv(2) == ["02/01/2025"]
    assert uv(0) == ["A", "B"]
    assert uv(1) == ["10.00", "20.00"]

    assert proxy._ignore_col is None
    proxy.clear_all_filters()
    assert proxy.visible_source_rows() == [0, 1, 2, 3]


def test_popup_selected_values_and_no_residual(qapp):
    g = _chained_grid()
    proxy = g._proxy

    m = HeaderContextMenu(1, "Valor", ["10.00", "20.00", "30.00", "40.00"],
                          selected_values={"10.00", "20.00"})
    states = [m._list.item(i).checkState() for i in range(m._list.count())]
    assert states == [Qt.CheckState.Checked, Qt.CheckState.Checked,
                      Qt.CheckState.Unchecked, Qt.CheckState.Unchecked]

    m2 = HeaderContextMenu(1, "Valor", ["10.00", "20.00"])
    assert all(m2._list.item(i).checkState() == Qt.CheckState.Checked
               for i in range(m2._list.count()))

    proxy.set_value_filter(1, {"10.00"})
    assert proxy.get_value_filter(1) == {"10.00"}
    g._on_value_filter(1, ["10.00", "20.00", "30.00", "40.00"])
    assert proxy.get_value_filter(1) is None
    assert 1 not in proxy._value_filters


def test_chained_popup_flow(qapp):
    g = _chained_grid()
    proxy = g._proxy
    proxy.set_value_filter(0, {"A"})
    proxy.set_value_filter(1, {"10.00", "20.00"})

    captured = []
    orig = HeaderContextMenu.exec
    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    try:
        g._header.logicalIndexAt = lambda p: 2
        g._header._show_context_menu(QPoint(5, 5))
        m3 = captured[-1]
        texts = [leaf.text(0) for leaf in _iter_tree_leaves(m3._tree.invisibleRootItem())]
        assert texts == ["01/01/2025", "02/01/2025"]

        captured.clear()
        g._header.logicalIndexAt = lambda p: 1
        g._header._show_context_menu(QPoint(5, 5))
        m4 = captured[-1]
        st = [m4._list.item(i).checkState() == Qt.CheckState.Checked
              for i in range(m4._list.count())]
        assert st == [True, True]
    finally:
        HeaderContextMenu.exec = orig


def test_buttons_select_all_apply_cancel(qapp):
    m = HeaderContextMenu(0, "C", ["a1", "a2", "b1", "b2"])
    assert m._list is not None and m._tree is None
    m._select_none()
    m._search.setText("b")
    for _ in range(3):
        qapp.processEvents()
    visible = [m._list.item(i).text() for i in range(m._list.count())
               if not m._list.item(i).isHidden()]
    assert visible == ["b1", "b2"]
    m._select_all()
    states = {m._list.item(i).text(): m._list.item(i).checkState()
              for i in range(m._list.count())}
    assert states["b1"] == Qt.CheckState.Checked and states["b2"] == Qt.CheckState.Checked
    assert states["a1"] == Qt.CheckState.Unchecked and states["a2"] == Qt.CheckState.Unchecked
    m._search.clear()
    for _ in range(3):
        qapp.processEvents()
    m._select_all()
    assert all(m._list.item(i).checkState() == Qt.CheckState.Checked
               for i in range(m._list.count()))

    emitted, closed = [], []
    m2 = HeaderContextMenu(0, "C", ["x", "y", "z"])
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
    m3 = HeaderContextMenu(0, "C", ["x", "y", "z"])
    m3.valueFilterChanged.connect(lambda col, sel: emitted2.append((col, sel)))
    m3._list.item(1).setCheckState(Qt.CheckState.Unchecked)
    m3.close()
    assert emitted2 == []


def test_buttons_clear_filter(qapp):
    cleared = []
    m4 = HeaderContextMenu(0, "C", ["x", "y", "z"], selected_values={"x", "y"})
    assert m4._btn_clear.isEnabled()
    m4.clearFilterRequested.connect(lambda col: cleared.append(col))
    m4._clear_filter()
    assert cleared == [0]
    m5 = HeaderContextMenu(0, "C", ["x"])
    assert not m5._btn_clear.isEnabled()


def test_buttons_apply_none_and_all_available(qapp):
    g = setup_table(columns=[ColumnDef("A", type="text")],
                    data=[["x"], ["y"], ["z"]], filters=True)
    m6 = HeaderContextMenu(0, "A", g._header._get_unique_values(0))
    m6.valueFilterChanged.connect(g._on_value_filter)
    m6._select_none()
    m6._apply_filter()
    for _ in range(5):
        qapp.processEvents()
    assert g.proxy.rowCount() == 0

    g2 = setup_table(columns=[ColumnDef("Codigo", type="text"),
                              ColumnDef("Valor", type="number", format="#,##0.00")],
                     data=[["A", 10.0], ["A", 20.0], ["B", 30.0], ["B", 40.0]],
                     filters=True)
    g2._proxy.set_value_filter(0, {"A"})
    avail = set(g2._header._get_unique_values(1))
    assert avail == {"10.00", "20.00"}
    g2._on_value_filter(1, list(avail))
    assert g2._proxy.get_value_filter(1) is None
    assert g2.proxy.rowCount() == 2

