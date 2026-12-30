import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_edited_view(grid):
    grid.set_drag_drop(True)
    grid.move_node("101","b")
    grid.set_column_visible("code",False)
    grid.sort_by("amount","desc")
    grid.set_filter("amount","lt","0")
    s=sheet(grid)
    assert s.max_column==2 and s["B5"].value==-5
    grid.set_summary_scope("all")
    s=sheet(grid,include_formulas=True)
    assert s["B5"].value==17


def test_options_menu(grid):
    menu = grid.build_options_menu()
    sub = next(action.menu() for action in menu.actions() if action.menu())
    actions = {a.text():a for a in sub.actions()}
    assert not actions["Ruta de cada centro"].isEnabled()
    actions["Solo centros filtrados"].trigger()
    assert grid.get_excel_config().scope=="leaves"
    actions["Barras de progreso"].trigger()
    assert not grid.get_excel_config().include_progress_bars
    assert grid.get_excel_config().include_conditional_formatting


def test_export_failure(grid,tmp_path):
    errors=[]
    grid.exportFailed.connect(errors.append)
    assert grid.export_excel(tmp_path/"missing"/"file.xlsx",open_file=False) is None
    assert errors
    assert grid.export_excel_bytes()
