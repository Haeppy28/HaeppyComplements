import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")
from test_htg_excel_export import sheet


def test_progress_and_color(grid):
    from haeppycomplements.haeppytreegrid import ProgressStyle,ConditionalRule,ConditionalStyle
    grid.set_progress_style("amount",ProgressStyle())
    grid.add_rule(ConditionalRule("loss","amount","lt",0,ConditionalStyle("#cc2244","#ffeeee")))
    s = sheet(grid)
    assert s["C5"].fill.fgColor.rgb.endswith("FFEEEE")
    assert s["C5"].border.bottom.style=="thin"
    assert len(s.conditional_formatting)>0
    plain=sheet(grid,include_progress_bars=False)
    assert not len(plain.conditional_formatting)
    assert plain["C5"].fill.fgColor.rgb==s["C5"].fill.fgColor.rgb
    assert len(sheet(grid,include_conditional_formatting=False).conditional_formatting)>0
