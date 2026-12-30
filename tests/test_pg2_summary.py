"""Summary bar: operations, "Recuento 2 de 5", menus, alignment under columns."""
from PySide6.QtCore import QPoint

from haeppycomplements.powergrid import ColumnDef, PowerGrid

from pg_helpers import pump, users_grid

ROWS = [{"t": "a", "n": 10.0, "d": __import__("datetime").date(2026, 1, d)} for d in (5, 3, 9)] + \
       [{"t": "b", "n": 2.5, "d": None}, {"t": "", "n": None, "d": __import__("datetime").date(2026, 2, 1)}]
COLS = [ColumnDef("t", "Texto"), ColumnDef("n", "Valor", type="number"),
        ColumnDef("d", "Fecha", type="date")]


def make(**kw):
    g = PowerGrid(COLS, ROWS, summary=True, **kw)
    g.resize(700, 300)
    g.show()
    return g


def test_each_operation_on_numbers(qapp):
    g = make()
    expected = {"count": "4", "distinct": "2", "sum": "32,50", "avg": "8,13",
                "min": "2,50", "max": "10,00"}
    for op, text in expected.items():
        g.set_summary("n", op)
        assert g.summary_value("n") == text, op
        assert g.summary_op("n") == op
    g.set_summary("n", None)
    assert g.summary_value("n") == "" and g._summary_bar.cell_text(1) == ""


def test_dates_and_text_min_max_distinct(qapp):
    g = make()
    g.set_summary("d", "min")
    assert g.summary_value("d") == "03/01/2026"
    g.set_summary("d", "max")
    assert g.summary_value("d") == "01/02/2026"
    g.set_summary("t", "min")
    assert g.summary_value("t") == "a"
    g.set_summary("t", "max")
    assert g.summary_value("t") == "b"
    g.set_summary("t", "distinct")
    assert g.summary_value("t") == "2"
    g.set_summary("d", "sum")          # not allowed for dates: ignored
    assert g.summary_op("d") == "max"


def test_cell_text_and_recuento_n_de_total(qapp):
    g = users_grid(qapp, summary=True)
    g.set_summary("user", "count")
    cell = g._summary_bar.cells[0]
    assert cell.text() == "Recuento <b>5</b>"
    g.set_filter("profile", "starts", "analista")
    assert g.summary_value("user") == "2 de 5"
    assert cell.text() == "Recuento <b>2 de 5</b>"
    g.set_summary("last", "max")
    assert g.summary_value("last") == "02/12/2026"
    assert g._summary_bar.cells[4].text() == "Máx <b>02/12/2026</b>"
    g.clear_filters()
    assert g.summary_value("user") == "5"


def test_values_use_only_visible_rows(qapp):
    g = make()
    g.set_summary("n", "sum")
    g.set_filter("t", "eq", "a")
    assert g.summary_value("n") == "30,00"


def test_default_summary_from_column_def(qapp):
    cols = [ColumnDef("n", type="number", summary="sum"), ColumnDef("t", summary="count")]
    g = PowerGrid(cols, [{"n": 1, "t": "x"}, {"n": 2, "t": "y"}], summary=True)
    assert g.summary_value("n") == "3,00" and g.summary_value("t") == "2"


def test_menu_options_per_type(qapp):
    g = make()
    def texts(menu):
        return [a.text() for a in menu.actions() if a.text()]
    num = g.build_summary_menu("n")
    assert texts(num) == ["Ninguno", "Recuento", "Recuento de distintos",
                          "Suma", "Promedio", "Mínimo", "Máximo", "Resumen calculado…"]
    assert num.actions()[0].isEnabled()
    for key in ("d", "t"):
        m = g.build_summary_menu(key)
        assert texts(m) == ["Ninguno", "Recuento", "Recuento de distintos", "Mínimo",
                                "Máximo", "Suma y Promedio: solo números"]
        assert not m.actions()[-1].isEnabled()
    g.set_summary("n", "avg")
    m = g.build_summary_menu("n")
    assert m.summary_actions["avg"].isChecked() and not m.summary_actions[None].isChecked()
    m.summary_actions["sum"].trigger()
    assert g.summary_op("n") == "sum"
    m = g.build_summary_menu("n")
    m.summary_actions[None].trigger()
    assert g.summary_op("n") is None


def test_clicking_a_cell_opens_menu_and_flags_active(qapp):
    g = make()
    cell = g._summary_bar.cells[1]
    assert cell.property("active") is False
    cell.clicked.emit(1)
    assert cell.property("active") is True       # while its menu is open
    g._options_popup.close()
    assert cell.property("active") is False


def test_cells_align_under_columns(qapp):
    g = make()
    pump(qapp, 8)
    bar, hdr = g._summary_bar, g.header

    def check():
        for logical in range(3):
            cell = bar.cells[logical]
            if hdr.isSectionHidden(logical):
                assert cell.isHidden()
                continue
            cell_x = cell.mapTo(g, QPoint(0, 0)).x()
            sec_x = hdr.viewport().mapTo(g, QPoint(hdr.sectionViewportPosition(logical), 0)).x()
            assert cell_x == sec_x, logical
            assert cell.width() == hdr.sectionSize(logical)

    assert bar.objectName() == "PowerGridSummaryBar" and bar.height() == 34
    check()
    hdr.resizeSection(0, 220)
    pump(qapp)
    check()
    g.move_column("d", 0)
    pump(qapp)
    check()
    g.set_column_visible("n", False)
    pump(qapp)
    check()
    g.set_column_visible("n", True)
    g.resize(260, 300)
    pump(qapp, 8)
    g.table_view.horizontalScrollBar().setValue(40)
    pump(qapp)
    check()


def test_summary_visibility_toggle(qapp):
    g = make()
    assert g.summary_visible()
    g.set_summary_visible(False)
    assert not g.summary_visible()
    g2 = users_grid(qapp)
    assert not g2.summary_visible() and not g2.summary_enabled()


def test_summary_keeps_empty_neighbour_clickable(qapp):
    from haeppycomplements.powergrid import PowerGrid, ColumnDef
    cols = [ColumnDef("u", "Usuario", width=60), ColumnDef("n", "Nombre", width=200),
            ColumnDef("d", "Fecha", type="date", width=120, summary="max")]
    rows = [{"u": "a", "n": "Ana", "d": "01/01/2026"}, {"u": "b", "n": "Beto", "d": "02/01/2026"}]
    g = PowerGrid(cols, rows, summary=True)
    g.set_summary("u", "count")
    g.resize(600, 300)
    g.show()
    qapp.processEvents()
    g.set_filter("n", "contains", "ana")
    qapp.processEvents()
    bar = g._summary_bar
    assert bar.cells[0].width() == 60
    cell = bar.cells[1]
    assert cell.parentWidget().childAt(cell.geometry().center()) is cell
    assert bar.cells[2].width() == 120
    g.close()


def test_empty_text_is_display_only(qapp):
    from haeppycomplements.powergrid import PowerGrid, ColumnDef
    cols = [ColumnDef("u", "Usuario"), ColumnDef("d", "Último", type="datetime", empty_text="Nunca")]
    g = PowerGrid(cols, [{"u": "a", "d": None}, {"u": "b", "d": "02/12/2026 3:05 p. m."}])
    model = g.model
    assert model.index(0, 1).data() == "Nunca"
    g.set_filter("d", "contains", "nunca")
    assert g.visible_row_count() == 0


def test_paging_summary_does_not_replace_bar(qapp):
    from haeppycomplements.powergrid import PagingConfig
    g = make()
    bar = g._summary_bar
    g.set_summary("n", "sum")
    full = g.summary_value("n")
    g.set_paging(PagingConfig(mode="paged", page_size=2))
    assert g.summary_value("n") != full
    g.set_summary_scope("filtered")
    assert g._summary_bar is bar and g.summary_value("n") == full
    g.close()
