import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_reference_leaves(grid):
    s = sheet(grid,include_formulas=True)
    assert s["C2"].value=="=SUM(C4:C5,C7)"
    assert s["C3"].value=="=SUM(C4:C5)"
    assert s["C8"].value==s["C2"].value
    grid.set_aggregation("amount","avg")
    assert sheet(grid,include_formulas=True)["C2"].value=="=AVERAGE(C4:C5,C7)"


def test_fallback(grid):
    warnings=[]
    grid.exportWarning.connect(warnings.append)
    grid.collapse_node("a")
    s=sheet(grid,scope="visible",include_formulas=True)
    assert s["C2"].value==17 and s["C3"].value==15 and warnings
    grid.set_aggregation("amount",lambda nodes: len(nodes))
    assert sheet(grid,include_formulas=True)["C2"].value==3


def test_text_min_and_display(grid):
    grid.set_summary("code","min")
    s=sheet(grid,include_formulas=True)
    assert s["B8"].value=="101"
    assert sheet(grid,include_formulas=True,value_mode="display")["C2"].data_type=="s"
