"""Date tree of the value-filter popup (Year -> Month -> Date)."""
from PySide6.QtCore import Qt

from haeppycomplements.powergrid.ui.filter_menu import ValueFilterMenu, _iter_tree_leaves


def _tree_menu(values):
    return ValueFilterMenu(0, "Fecha", values, col_type="date", date_format="dd/MM/yyyy")


def test_date_tree_structure_and_collapsed(qapp):
    m = _tree_menu(["01/01/2026", "02/01/2026", "05/01/2026", "03/02/2026",
                    "10/02/2026", "15/12/2025", "20/12/2025", "basura"])
    assert m._tree is not None and m._list is None
    root = m._tree.invisibleRootItem()

    years = sorted(root.child(i).text(0) for i in range(root.childCount()))
    assert years == ["2025", "2026", "Otros"]

    # Collapsed by default: years are listed, months are closed.
    for i in range(root.childCount()):
        year_item = root.child(i)
        assert year_item.isExpanded(), year_item.text(0)
        for j in range(year_item.childCount()):
            assert not year_item.child(j).isExpanded(), year_item.child(j).text(0)

    y26 = next(root.child(i) for i in range(root.childCount())
               if root.child(i).text(0) == "2026")
    months26 = sorted(y26.child(j).text(0) for j in range(y26.childCount()))
    assert months26 == ["Enero", "Febrero"]
    feb = next(y26.child(j) for j in range(y26.childCount())
               if y26.child(j).text(0) == "Febrero")
    assert sorted(feb.child(k).text(0) for k in range(feb.childCount())) == \
        ["03/02/2026", "10/02/2026"]


def test_date_tree_hierarchy_propagation(qapp):
    m = _tree_menu(["01/01/2026", "02/01/2026", "03/02/2026", "15/12/2025"])
    root = m._tree.invisibleRootItem()
    y26 = next(root.child(i) for i in range(root.childCount())
               if root.child(i).text(0) == "2026")
    feb = next(y26.child(j) for j in range(y26.childCount())
               if "feb" in y26.child(j).text(0).lower())

    feb.setCheckState(0, Qt.CheckState.Unchecked)
    assert all(feb.child(k).checkState(0) == Qt.CheckState.Unchecked
               for k in range(feb.childCount()))
    assert y26.checkState(0) == Qt.CheckState.PartiallyChecked

    for j in range(y26.childCount()):
        y26.child(j).setCheckState(0, Qt.CheckState.Unchecked)
    y26.setCheckState(0, Qt.CheckState.Checked)
    assert all(y26.child(j).child(k).checkState(0) == Qt.CheckState.Checked
               for j in range(y26.childCount())
               for k in range(y26.child(j).childCount()))


def test_date_tree_search_and_select_visible(qapp):
    m = _tree_menu(["01/01/2026", "02/01/2026", "05/01/2026", "15/12/2025"])
    root = m._tree.invisibleRootItem()

    m._search.setText("15/12")
    visible = [l.text(0) for l in _iter_tree_leaves(root) if not l.isHidden()]
    assert visible == ["15/12/2025"]
    m._search.clear()

    m._select_none()
    m._search.setText("05/01")
    m._select_all()
    selected = [l.text(0) for l in _iter_tree_leaves(root)
                if l.checkState(0) == Qt.CheckState.Checked]
    assert selected == ["05/01/2026"]
    m._search.clear()


def test_date_tree_apply_collects_checked(qapp):
    emitted = []
    m = ValueFilterMenu(0, "Fecha", ["01/01/2026", "02/01/2026", "15/12/2025"],
                        col_type="date", date_format="dd/MM/yyyy")
    m.valueFilterChanged.connect(lambda col, sel: emitted.append((col, sel)))
    target = next(l for l in _iter_tree_leaves(m._tree.invisibleRootItem())
                  if l.text(0) == "15/12/2025")
    target.setCheckState(0, Qt.CheckState.Unchecked)
    m._apply_filter()
    assert emitted == [(0, ["01/01/2026", "02/01/2026"])]


def test_date_tree_previous_selection(qapp):
    m = ValueFilterMenu(0, "Fecha", ["01/01/2026", "02/01/2026", "15/12/2025"],
                        col_type="date", date_format="dd/MM/yyyy",
                        selected_values={"01/01/2026"})
    sel = [l.text(0) for l in _iter_tree_leaves(m._tree.invisibleRootItem())
           if l.checkState(0) == Qt.CheckState.Checked]
    assert sel == ["01/01/2026"]
    assert m._btn_clear.isEnabled()


def test_date_column_popup_uses_tree_from_grid(qapp):
    import datetime as dt
    from haeppycomplements.powergrid import ColumnDef, PowerGrid
    g = PowerGrid([ColumnDef("d", "Fecha", type="date")],
                  [{"d": dt.date(2026, 1, 5)}, {"d": dt.date(2026, 2, 7)},
                   {"d": dt.date(2025, 12, 1)}])
    menu = g.build_value_filter_menu(0)
    assert menu._tree is not None
    # values are sorted by date, not alphabetically
    leaves = [l.text(0) for l in _iter_tree_leaves(menu._tree.invisibleRootItem())]
    assert leaves == ["01/12/2025", "05/01/2026", "07/02/2026"]
    target = next(l for l in _iter_tree_leaves(menu._tree.invisibleRootItem())
                  if l.text(0) == "07/02/2026")
    target.setCheckState(0, Qt.CheckState.Unchecked)
    menu._apply_filter()
    assert g.visible_row_count() == 2
