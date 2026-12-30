import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_headers(grid):
    from haeppycomplements.haeppytreegrid import HeaderGroup,HeaderConfig
    grid.set_header_config(HeaderConfig([HeaderGroup("g","Info",["name","code"])]))
    grid.set_frozen_count(2)
    s = sheet(grid)
    assert str(s.merged_cells)=="A1:B1" and s.freeze_panes=="C3"
    s = sheet(grid,include_multilevel_headers=False,freeze_headers=False,freeze_columns=False)
    assert not s.merged_cells and not s.freeze_panes
