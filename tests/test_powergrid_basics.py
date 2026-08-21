"""Tests basicos de PowerGrid: modelo, orden, copia, popup, demos y estilos custom."""
import importlib.util
import os
import sys

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QGuiApplication

from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef
from haeppycomplements.powergrid.ui.filter_menu import HeaderContextMenu
from haeppycomplements.powergrid.features.excel_export import (
    extract_style, _qt_date_format_to_excel,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Los demos viven en examples/powergrid_examples (layout de este repo).
# Se deja fallback al layout antiguo (examples directo) por compatibilidad.
_EXAMPLES_CANDIDATES = [
    os.path.join(ROOT, "examples", "powergrid_examples"),
    os.path.join(ROOT, "examples"),
]
EXAMPLES = next((p for p in _EXAMPLES_CANDIDATES
                 if os.path.exists(os.path.join(p, "demo_nomina_db.py"))),
                _EXAMPLES_CANDIDATES[0])


def _make_grid():
    cols = [ColumnDef("Codigo", type="text"), ColumnDef("Valor", type="number"),
            ColumnDef("Fecha", type="date", width=100, format="dd/MM/yyyy"),
            ColumnDef("Sel", type="checkbox", width=60)]
    data = [["C", 30.0, "03/01/2025", True],
            ["A", 10.5, "01/01/2025", False],
            ["B", 20.0, "02/01/2025", True]]
    return setup_table(columns=cols, data=data, filters=True, filter_type="both",
                       sortable=True, filter_visible=True)


def test_sort_and_copy(qapp):
    g = _make_grid()
    proxy = g.proxy

    def first(col):
        return g._model.get_raw_value(proxy.mapToSource(proxy.index(0, 0)).row(), col)

    g.sort_by_column(0, Qt.SortOrder.AscendingOrder)
    assert first(0) == "A"
    g.sort_by_column(0, Qt.SortOrder.DescendingOrder)
    assert first(0) == "C"
    g.sort_by_column(0, None)
    assert first(0) == "C" and first(1) == 30.0
    g.sort_by_column(1, Qt.SortOrder.AscendingOrder)
    assert first(1) == 10.5
    g.sort_by_column(2, Qt.SortOrder.DescendingOrder)
    assert first(2) == "03/01/2025"

    clip = QGuiApplication.clipboard()
    g.sort_by_column(0, None)
    g.copy_table()
    lines = clip.text().split("\n")
    assert lines[0] == "Codigo\tValor\tFecha\tSel"
    assert lines[1] == "C\t30\t03/01/2025\tVerdadero" and len(lines) == 4
    assert g._cell_to_text(1000.0) == "1000"
    assert g._cell_to_text(True) == "Verdadero"
    assert g._cell_to_text(None) == ""


def test_context_menu_popup(qapp):
    g = _make_grid()
    captured = []
    orig = HeaderContextMenu.exec
    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    g._header.logicalIndexAt = lambda p: 0
    try:
        g._header._show_context_menu(QPoint(5, 5))
    finally:
        HeaderContextMenu.exec = orig
    m = captured[-1]
    texts = [a.text() for a in m.actions() if a.text()]
    assert "Ascendente" in texts and "Quitar orden" in texts
    assert "Copiar tabla al portapapeles" in texts
    assert m._list is not None

    # Columna checkbox: popup sin lista plana.
    captured.clear()
    orig_idx = g._header.logicalIndexAt
    orig_show = g._header._show_context_menu

    def show_col3(pos):
        g._header.logicalIndexAt = lambda p: 3
        try:
            orig_show(pos)
        finally:
            g._header.logicalIndexAt = orig_idx

    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    try:
        show_col3(QPoint(5, 5))
    finally:
        HeaderContextMenu.exec = orig
    assert captured[-1]._list is None


def test_menu_signals_and_icon_swap(qapp):
    g = _make_grid()
    proxy = g.proxy

    def first(col):
        return g._model.get_raw_value(proxy.mapToSource(proxy.index(0, 0)).row(), col)

    clip = QGuiApplication.clipboard()
    m2 = HeaderContextMenu(0, "Codigo", ["A", "B", "C"], None,
                           current_sort=(0, Qt.SortOrder.AscendingOrder),
                           filter_row_visible=True)
    assert m2._act_asc.isChecked() and m2._act_clear.isEnabled()
    m2.sortRequested.connect(g.sort_by_column)
    m2.filterRowToggleRequested.connect(g.set_filter_visible)
    m2.copyTableRequested.connect(g.copy_table)
    m2._act_desc.trigger()
    assert first(0) == "C"
    m2._act_filters.toggle()
    assert not g.is_filter_visible()
    m2._act_filters.toggle()
    assert g.is_filter_visible()
    m2._act_copy.trigger()
    assert "Codigo" in clip.text()
    m2._act_asc.trigger()
    assert m2._act_desc.isChecked() is False
    assert not m2._act_desc.icon().isNull()


def test_excel_filter_popup(qapp):
    g = _make_grid()
    m3 = HeaderContextMenu(1, "Valor", g._header._get_unique_values(1))
    m3.valueFilterChanged.connect(g._on_value_filter)
    for i in range(m3._list.count()):
        if m3._list.item(i).text() == "10.50":
            m3._list.item(i).setCheckState(Qt.CheckState.Unchecked)
    m3._apply_filter()
    for _ in range(5):
        qapp.processEvents()
    assert g.proxy.rowCount() == 2


def test_boxes_filter_type(qapp):
    g2 = setup_table(columns=[ColumnDef("A", type="text")], data=[["x"]],
                     filters=True, filter_type="boxes")
    assert g2._context_filters is False



def test_extract_style_custom():
    custom = """
/* Tema personalizado */
PowerTableView QHeaderView::section {
    background-color: #0066cc;
    color: #f0f0f0;
    font-weight: bold;
    font-family: "Calibri";
    font-size: 11pt;
    border-bottom: 1px solid #004080;
}
PowerTableView QTableView {
    background-color: rgb(255, 251, 240);
    font-family: "Calibri";
    font-size: 10pt;
}
PowerTableView QTableView::item {
    color: #111111;
    border-bottom: 1px solid #dddddd;
}
PowerTableView QTableView::item:alternate {
    background-color: #d8e4f0;
}
"""
    s = extract_style(custom)
    assert s["header_bg"] == "0066CC"
    assert s["header_fg"] == "F0F0F0"
    assert s["header_font"] == "Calibri" and s["header_size"] == 11.0
    assert s["header_bold"] is True
    assert s["header_border"] == "004080"
    assert s["table_bg"] == "FFFBF0"
    assert s["item_color"] == "111111"
    assert s["item_border"] == "DDDDDD"
    assert s["zebra_bg"] == "D8E4F0"
    assert s["font"] == "Calibri" and s["font_size"] == 10.0

    assert _qt_date_format_to_excel("dd/MM/yyyy") == "DD/MM/YYYY"
    assert _qt_date_format_to_excel("yyyy-MM-dd") == "YYYY-MM-DD"
    assert _qt_date_format_to_excel("dd/MM/yyyy HH:mm") == "DD/MM/YYYY HH:mm"
    assert _qt_date_format_to_excel("HH:mm:ss") == "HH:mm:ss"


def test_demos_load(qapp):
    """Carga las demos del repo: construyen la ventana y abren el popup."""
    # demo_nomina_db requiere la base SQLite local (nomina.db, NO versionada en
    # git). Si no existe (p. ej. en CI) se omite esa demo y el resto se prueba.
    db_path = os.path.join(EXAMPLES, "example_db_sql", "nomina.db")
    nomina_ok = os.path.exists(db_path)
    captured = []
    orig = HeaderContextMenu.exec
    HeaderContextMenu.exec = lambda self, *a, **k: captured.append(self)
    try:
        for name, fname, cls in [
            ("dnd3", "demo_nomina_db.py", "NominaDbWindow"),
            ("dco3", "demo_contable.py", "DemoWindow"),
            ("dsc3", "demo_style_contable.py", "DemoStyleWindow"),
            ("dlz3", "demo_lazy_subtables.py", "LazyDemoWindow"),
        ]:
            if fname == "demo_nomina_db.py" and not nomina_ok:
                continue  # base de datos ausente (CI): se omite esta demo
            path = os.path.join(EXAMPLES, fname)
            spec = importlib.util.spec_from_file_location(name, path)
            mm = importlib.util.module_from_spec(spec)
            sys.modules[name] = mm
            spec.loader.exec_module(mm)
            ww = getattr(mm, cls)()
            ww.show()
            for _ in range(25):
                qapp.processEvents()
            hdr = ww.grid._header
            if hasattr(hdr, "_show_context_menu"):
                hdr.logicalIndexAt = lambda p: 0
                captured.clear()
                try:
                    hdr._show_context_menu(QPoint(5, 5))
                finally:
                    pass
                assert captured, name
            ww.close()
    finally:
        HeaderContextMenu.exec = orig

def test_add_remove_load_toggle(qapp):
    g = _make_grid()
    n0 = g.model.rowCount()
    g.add_row()
    assert g.model.rowCount() == n0 + 1
    g.table_view.setCurrentIndex(g.proxy.index(0, 0))
    g.delete_selected_row()
    assert g.model.rowCount() == n0
    g.load_data([["X", 1.0, "01/01/2025", True]])
    assert g.model.rowCount() == 1
    g.toggle_filters()
    assert not g.is_filter_visible()
    g.toggle_filters()
    assert g.is_filter_visible()
    assert not g.is_expandable()
    g.set_expandable(True)
    assert g.is_expandable()
    g.set_expandable(False)
