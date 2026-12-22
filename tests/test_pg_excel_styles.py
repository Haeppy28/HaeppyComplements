from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
import pytest
from openpyxl import load_workbook


@pytest.mark.parametrize("theme", ["light","dark"])
def test_active_theme(qapp,tmp_path,theme):
    g = PowerGrid([ColumnDef("x",type="number",summary="sum")], [[1],[2]],summary=True)
    g.set_style(theme)
    g.set_tokens({"font_family":"Arial","font_size":"12pt","border":"#345678"})
    ws = load_workbook(g.export_excel(tmp_path/"a.xlsx",config=ExcelExportConfig(open_file=False))).active
    for cell,key in [("A1","header_bg"),("A2","surface"),("A3","zebra"),("A4","summary_bg")]:
        assert ws[cell].fill.fgColor.rgb[-6:] == g.tokens()[key][1:].upper()
        assert ws[cell].font.name == "Arial"
        assert ws[cell].font.sz == 12
        assert ws[cell].border.bottom.color.rgb[-6:] == "345678"
        assert ws[cell].border.left is None
