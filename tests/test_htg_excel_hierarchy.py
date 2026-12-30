import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_outline(grid):
    grid.collapse_node("a")
    s = sheet(grid)
    assert s.row_dimensions[3].collapsed
    assert s.row_dimensions[4].hidden and s.row_dimensions[4].outlineLevel==2
    assert s["A4"].alignment.indent==2
    assert not s.sheet_properties.outlinePr.summaryBelow
    assert not sheet(grid,preserve_expansion=False).row_dimensions[4].hidden


def test_depth(grid):
    from haeppycomplements.haeppytreegrid import TreeNode
    n = TreeNode("leaf","End")
    for i in range(9):
        n = TreeNode(str(i),"Branch",[n],expanded=True)
    grid.set_nodes([n])
    warnings = []
    grid.exportWarning.connect(warnings.append)
    s = sheet(grid)
    assert s.row_dimensions[11].outlineLevel==7 and warnings
