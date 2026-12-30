import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


@pytest.mark.parametrize("scope,count",[("tree",8),("visible",6),("leaves",5)])
@pytest.mark.parametrize("mode",["typed","display","raw"])
def test_modes(grid,scope,count,mode):
    grid.collapse_node("a")
    s = sheet(grid,scope=scope,value_mode=mode)
    assert s.max_row==count
    assert s.cell(count-1,3).value==("2" if mode=="display" else 2)
    assert s.cell(count,3).value==("Suma 17" if mode=="display" else 17)
