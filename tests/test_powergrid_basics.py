"""Basics: demos, popup flow from the header, checkbox select-all, add/remove, subtables."""
import importlib.util
import os
import sys

from PySide6.QtCore import QPoint
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QMenu

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.ui.filter_menu import ColumnMenu

from pg_helpers import pump

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples", "powergrid_examples")


def _make_grid():
    cols = [ColumnDef("code", "Codigo"), ColumnDef("val", "Valor", type="number"),
            ColumnDef("date", "Fecha", type="date", width=100),
            ColumnDef("sel", "Sel", type="checkbox", width=60)]
    data = [["C", 30.0, "03/01/2025", True],
            ["A", 10.5, "01/01/2025", False],
            ["B", 20.0, "02/01/2025", True]]
    return PowerGrid(cols, data)


def test_header_right_click_builds_column_menu(qapp):
    g = _make_grid()
    g.resize(500, 300)
    g.show()
    pump(qapp)
    captured = []
    g.header.contextRequested.disconnect()
    g.header.contextRequested.connect(lambda col, pos: captured.append(g.build_column_menu(col)))
    g.header.customContextMenuRequested.emit(QPoint(g.header.sectionViewportPosition(1) + 5, 10))
    assert len(captured) == 1 and isinstance(captured[0], ColumnMenu)
    assert captured[0].actions()[0].text() == "Ordenar ascendente"


def test_real_context_menu_opens(qapp):
    g = _make_grid()
    g.resize(500, 300)
    g.show()
    pump(qapp)
    g.header.customContextMenuRequested.emit(QPoint(5, 10))
    pump(qapp)
    assert isinstance(g._options_popup, QMenu) and g._options_popup.isVisible()
    g._options_popup.close()


def test_data_context_menu_and_row_copy(qapp):
    g = _make_grid()
    g.resize(500, 300)
    g.show()
    pump(qapp)
    pos = g.table_view.visualRect(g.proxy.index(0, 0)).center()
    menu = g._build_data_context_menu(pos)
    assert [a.text() for a in menu.actions() if a.text()] == ["Copiar"]
    menu.actions()[0].trigger()
    assert QGuiApplication.clipboard().text() == "C\t30,00\t03/01/2025\tVerdadero"
    g.set_expandable(True)
    menu = g._build_data_context_menu(pos)
    assert [a.text() for a in menu.actions() if a.text()] == ["Mostrar detalle", "Copiar"]


def test_add_remove_toggle(qapp):
    g = _make_grid()
    n0 = g.row_count()
    g.add_row(["D", 1.0, "01/01/2025", True])
    assert g.row_count() == n0 + 1
    g.table_view.setCurrentIndex(g.proxy.index(0, 0))
    assert g.delete_selected_row() and g.row_count() == n0
    g.set_rows([["X", 1.0, "01/01/2025", True]])
    assert g.row_count() == 1
    g.set_filters_visible(False)
    assert not g.filters_visible()
    g.set_filters_visible(True)
    assert g.filters_visible()
    assert not g.is_expandable()
    g.set_expandable(True)
    assert g.is_expandable()
    g.set_expandable(False)


def test_subtable_preloaded_and_title(qapp):
    g = _make_grid()
    g.set_subtable_data({0: [["Cuenta 1", 5.0], ["Cuenta 2", 6.0]]},
                        [ColumnDef("acc", "Cuenta"), ColumnDef("v", "Valor", type="number")],
                        title="Detalle de {Codigo} ({valor})")
    g.set_expandable(True)
    g._toggle_subtable(0)
    assert g._sub_open and g.sub_grid().row_count() == 2
    assert g._sub_title_label.text() == "Detalle de C (30,00)"
    g._toggle_subtable(0)
    assert not g._sub_open
    g._toggle_subtable(1)                      # no data for that row: opens empty
    assert g.sub_grid().row_count() == 0
    g._close_subtable()


def test_subtable_lazy_signal_and_loader(qapp):
    cols = [ColumnDef("code", "Codigo", is_key=True), ColumnDef("n", "N")]
    g = PowerGrid(cols, [["DOC-1", 1], ["DOC-2", 2]])
    requests = []
    g.subtableKeyRequested.connect(requests.append)
    g.set_subtable_data(None, [ColumnDef("x", "X")], title="Detalle {KEY}")
    g.set_expandable(True)
    g._toggle_subtable(1)
    assert requests == ["DOC-2"] and g._sub_title_label.text() == "Detalle DOC-2"
    g.load_subtable_data([["a"], ["b"]], key="DOC-1")        # stale answer: ignored
    assert g.sub_grid().row_count() == 0
    g.load_subtable_data([["a"], ["b"]], key="DOC-2")
    assert g.sub_grid().row_count() == 2
    g._close_subtable()

    g.set_subtable_loader(lambda key: [[f"{key}-1"]])
    g._toggle_subtable(0)
    assert g.sub_grid().visible_rows() == [[f"DOC-1-1"]]
    # nested subtable
    inner = g.sub_grid()
    inner.set_subtable_data(None, [ColumnDef("y", "Y")])
    inner.set_expandable(True)
    inner.set_subtable_loader(lambda key: [["deep"]])
    inner._toggle_subtable(0)
    assert inner.sub_grid().row_count() == 1
    g._close_subtable()
    assert not inner._sub_open                  # cascade


def test_subtable_config_options(qapp):
    g = _make_grid()
    g.set_subtable_config([ColumnDef("a", "A", type="number", summary="sum")],
                          summary=True, filters=False, editable=True)
    sub = g.sub_grid()
    assert sub.summary_enabled() and not sub.filters_visible()
    assert sub.header.height() == 32


def test_demos_load(qapp):
    """Load the demos of the repo: they must build their window offscreen."""
    db_path = os.path.join(EXAMPLES, "example_db_sql", "nomina.db")
    nomina_ok = os.path.exists(db_path)
    for name, fname, cls in [
        ("dnd3", "demo_nomina_db.py", "NominaDbWindow"),
        ("dco3", "demo_contable.py", "DemoWindow"),
        ("dsc3", "demo_style_contable.py", "DemoStyleWindow"),
        ("dlz3", "demo_lazy_subtables.py", "LazyDemoWindow"),
        ("dfp3", "demo_full_powergrid.py", None),
    ]:
        if fname in ("demo_nomina_db.py", "demo_full_powergrid.py") and not nomina_ok:
            continue            # SQLite file not versioned: skipped when missing
        path = os.path.join(EXAMPLES, fname)
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        if cls is None:
            cls = next(n for n in dir(mod) if n.endswith("Window") and n != "QMainWindow")
        win = getattr(mod, cls)()
        win.show()
        pump(qapp, 10)
        assert isinstance(win.grid, PowerGrid), name
        win.grid.build_column_menu(0)
        win.close()
