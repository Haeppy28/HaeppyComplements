"""Public API: row kinds, selection signals, activation, filters/visible rows."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from haeppycomplements.powergrid import ColumnDef, PowerGrid, PowerTableView

from pg_helpers import pump, users_grid, values


class Person:
    def __init__(self, code, name):
        self.code = code
        self.name = name


COLS = [ColumnDef("code", "Código", is_key=True), ColumnDef("name", "Nombre")]


def test_alias_and_version():
    from haeppycomplements import __version__, powergrid
    assert PowerTableView is PowerGrid
    assert powergrid.__version__ == __version__ == "2.3.0"


def test_dict_object_and_sequence_rows(qapp):
    rows_dict = [{"code": "a", "name": "Ana"}, {"code": "b", "name": "Beto"}]
    rows_obj = [Person("a", "Ana"), Person("b", "Beto")]
    rows_seq = [["a", "Ana"], ("b", "Beto")]
    for rows in (rows_dict, rows_obj, rows_seq):
        g = PowerGrid(COLS, rows)
        assert g.row_count() == 2 and g.visible_row_count() == 2
        assert g.model.display_text(1, 1) == "Beto"
        assert g.rows() == list(rows) and g.rows()[0] is rows[0]
        g.set_filter("name", "starts", "an")
        assert g.visible_row_count() == 1 and g.visible_rows()[0] is rows[0]
        assert g.selected_key() is None
        assert g.select_key("a") and g.selected_key() == "a"
        assert not g.select_key("b")          # filtered out
        assert not g.select_key("zzz")        # unknown


def test_rows_in_source_order_and_visible_rows_in_view_order(qapp):
    g = users_grid(qapp)
    g.sort_by("user", "asc")
    assert [r["user"] for r in g.rows()][0] == "mabc832"
    assert values(g, "user") == sorted(values(g, "user"))
    g.set_filter("state", "contains", "activo")
    assert values(g, "user") == sorted(values(g, "user"))


def test_set_rows_keeps_filters_and_sort(qapp):
    g = users_grid(qapp)
    g.set_filter("profile", "contains", "consulta")
    g.sort_by("user", "desc")
    g.set_rows(users_grid(qapp).rows() + [{"user": "zzz", "name": "Z", "profile": "Consulta",
                                            "state": "Activo", "last": None}])
    assert values(g, "user") == ["zzz", "cmartinez", "agarcia"]
    g.set_rows([])
    assert g.row_count() == 0 and g.visible_row_count() == 0


def test_row_selected_key_and_none_when_filtered_out(qapp):
    g = users_grid(qapp)
    seen = []
    g.rowSelected.connect(seen.append)
    assert g.select_key("jperez")
    assert seen == ["jperez"] and g.selected_key() == "jperez"
    g.set_filter("name", "contains", "juan")           # still visible: no new signal
    assert seen == ["jperez"]
    g.set_filter("name", "contains", "laura")          # hides the selected row
    assert seen == ["jperez", None] and g.selected_key() is None
    g.set_filter("name", "contains", "")
    assert g.select_key("agarcia") and seen[-1] == "agarcia"
    g.clear_selection()
    assert seen[-1] is None and g.selected_key() is None


def test_selection_survives_sort_and_filter_changes(qapp):
    g = users_grid(qapp)
    g.select_key("lrodriguez")
    g.sort_by("user", "desc")
    assert g.selected_key() == "lrodriguez"
    g.set_filter("profile", "contains", "analista")
    assert g.selected_key() == "lrodriguez"


def test_row_selected_by_click_and_set_rows(qapp):
    g = users_grid(qapp)
    seen = []
    g.rowSelected.connect(seen.append)
    view = g.table_view
    idx = g.proxy.index(2, 1)
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=view.visualRect(idx).center())
    assert seen == ["lrodriguez"]
    g.set_rows(g.rows()[:1])
    assert seen[-1] is None


def test_selected_key_without_key_column_is_row_index(qapp):
    g = PowerGrid([ColumnDef("a")], [{"a": "x"}, {"a": "y"}])
    g.sort_by("a", "desc")
    g.table_view.setCurrentIndex(g.proxy.index(0, 0))
    assert g.selected_key() == 1


def test_row_activated_by_enter_and_double_click(qapp):
    g = users_grid(qapp)
    seen = []
    g.rowActivated.connect(seen.append)
    g.select_key("jperez")
    g.table_view.setFocus()
    QTest.keyClick(g.table_view, Qt.Key.Key_Return)
    assert seen == ["jperez"]
    view = g.table_view
    pos = view.visualRect(g.proxy.index(0, 1)).center()
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    QTest.mouseDClick(view.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert seen[-1] == "mabc832"


def test_unknown_key_and_operator_errors(qapp):
    import pytest
    g = users_grid(qapp)
    with pytest.raises(KeyError):
        g.set_filter("nope", "contains", "x")
    with pytest.raises(KeyError):
        g.filter_of("nope")
    with pytest.raises(ValueError):
        g.set_filter("name", "weird", "x")
    with pytest.raises(ValueError):
        PowerGrid([ColumnDef("a"), ColumnDef("a")])
    with pytest.raises(ValueError):
        ColumnDef("a", type="bogus")


def test_value_filter_popup_combines_with_and(qapp):
    g = users_grid(qapp)
    g.set_filter("profile", "contains", "consulta")
    menu = g.build_value_filter_menu(3)      # state column
    shown = [menu._list.item(i).text() for i in range(menu._list.count())]
    assert shown == sorted(["Cambio pendiente", "Inactivo"])
    for i in range(menu._list.count()):
        if menu._list.item(i).text() == "Inactivo":
            menu._list.item(i).setCheckState(Qt.CheckState.Unchecked)
    menu._apply_filter()
    assert values(g, "user") == ["cmartinez"]
    assert g.proxy.get_value_filter(3) == {"Cambio pendiente"}


def test_value_filter_empty_cells_have_their_entry(qapp):
    g = users_grid(qapp)
    menu = g.build_value_filter_menu(4)      # last: one empty value
    shown = [menu._list.item(i).text() for i in range(menu._list.count())]
    assert shown[-1] == "(Vacías)" and len(shown) == 5
    menu._select_none()
    menu._list.item(shown.index("(Vacías)")).setCheckState(Qt.CheckState.Checked)
    menu._apply_filter()
    assert values(g, "user") == ["cmartinez"]


def test_column_menu_actions(qapp):
    g = users_grid(qapp)
    menu = g.build_column_menu(2)
    texts = [a.text() for a in menu.actions() if a.text()]
    assert texts == ["Columna · Perfil", "Ordenar ascendente", "Ordenar descendente",
                     "Quitar orden", "Filtrar por valores…", "Quitar filtro de la columna",
                     "Exportar a Excel", "Copiar al portapapeles", "Columnas…",
                     "Congelar hasta esta columna", "Descongelar columnas"]
    assert not menu.actions()[0].isEnabled()
    assert not menu.act_clear_sort.isEnabled() and not menu.act_clear_filter.isEnabled()
    menu.act_desc.trigger()
    assert g.sort_state() == ("profile", "desc")
    g.set_filter("profile", "contains", "con")
    g.proxy.set_value_filter(2, {"Consulta"})
    menu = g.build_column_menu(2)
    assert menu.act_clear_sort.isEnabled() and menu.act_clear_filter.isEnabled()
    menu.act_clear_filter.trigger()
    assert g.filter_of("profile") == ("contains", "") and g.proxy.get_value_filter(2) is None
    assert len(g.visible_rows()) == 5
    menu.act_clear_sort.trigger()
    assert g.sort_state() is None
    assert g.build_column_menu(4).act_values.isEnabled()


def test_checkbox_edit_and_select_all(qapp):
    cols = [ColumnDef("n", "N"), ColumnDef("c", "Sel", type="checkbox")]
    rows = [{"n": 1, "c": True}, {"n": 2, "c": False}, {"n": 3, "c": False}]
    g = PowerGrid(cols, rows)
    from PySide6.QtCore import Qt as _Qt
    assert g._header_check_state(1) == _Qt.CheckState.PartiallyChecked
    g._toggle_all_checked(1)
    assert all(r["c"] for r in g.rows())
    assert g._header_check_state(1) == _Qt.CheckState.Checked
    g._toggle_all_checked(1)
    assert not any(r["c"] for r in g.rows())
    idx = g.proxy.index(1, 1)
    assert g.proxy.setData(idx, _Qt.CheckState.Checked.value, _Qt.ItemDataRole.CheckStateRole)
    assert rows[1]["c"] is True


def test_header_checkbox_click_toggles_all(qapp):
    cols = [ColumnDef("n", "N"), ColumnDef("c", "Sel", type="checkbox", width=100)]
    g = PowerGrid(cols, [{"n": 1, "c": False}, {"n": 2, "c": False}])
    g.resize(400, 200)
    g.show()
    pump(qapp)
    hdr = g.header
    x = hdr.sectionViewportPosition(1) + 8 + 7
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(x, 16))
    assert all(r["c"] for r in g.rows())
    assert g.sort_state() is None


def test_inline_editing_updates_row_and_caches(qapp):
    import datetime as dt
    cols = [ColumnDef("n", "N", type="number", editable=True),
            ColumnDef("d", "D", type="date", editable=True),
            ColumnDef("t", "T", editable=True)]
    rows = [{"n": 1.0, "d": dt.date(2026, 1, 1), "t": "x"}]
    g = PowerGrid(cols, rows, editable=True)
    p = g.proxy
    assert p.setData(p.index(0, 0), "1.234,5")
    assert rows[0]["n"] == 1234.5 and g.model.display_text(0, 0) == "1.234,50"
    assert not p.setData(p.index(0, 0), "abc")
    assert p.setData(p.index(0, 1), dt.date(2027, 5, 6))
    assert rows[0]["d"] == dt.date(2027, 5, 6) and g.model.display_text(0, 1) == "06/05/2027"
    assert p.setData(p.index(0, 2), "nuevo")
    assert rows[0]["t"] == "nuevo"
    g.set_filter("t", "eq", "nuevo")
    assert g.visible_row_count() == 1
    p.setData(p.index(0, 2), "otro")
    pump(qapp)
    assert g.visible_row_count() == 0           # re-filtered after the edit


def test_add_and_delete_rows(qapp):
    g = users_grid(qapp)
    g.add_row({"user": "nuevo", "name": "N", "profile": "P", "state": "Activo", "last": None})
    assert g.row_count() == 6
    g.select_key("nuevo")
    assert g.delete_selected_row() and g.row_count() == 5
    assert g.remove_row(0) and g.row_count() == 4 and not g.remove_row(99)


def test_paging_options_are_opt_in(qapp):
    from haeppycomplements.powergrid import PagingConfig
    g = users_grid(qapp)
    assert g.get_paging().mode == "none" and g.paging_bar is None
    assert "Recargar datos" not in [a.text() for a in g.build_options_menu().actions()]
    g.set_paging(PagingConfig(mode="paged", page_size=2))
    assert "Recargar datos" in [a.text() for a in g.build_options_menu().actions()]
    g.clear_paging()
    assert not g.paging_bar.isVisible()
    g.close()
