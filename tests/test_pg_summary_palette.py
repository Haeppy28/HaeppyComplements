from io import BytesIO
import pytest
from test_summary_calculations import budget, PowerGrid
from haeppycomplements.powergrid import ExcelExportConfig
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig


def test_formula_color_and_value(budget):
    cell = budget._summary_bar.cells[3]
    for color in ("#08765d","#773fc1","#ae452a","#2563eb"):
        budget.set_tokens({"surface":"#ffffff","accent":color})
        assert color in cell.text() and "81,33 %" in cell.text()
    budget.set_tokens({"summary_calculation":"#543210"})
    budget.set_tokens({"accent":"#012345"})
    assert "#543210" in cell.text()
    assert budget.summary_raw_value("rate") == pytest.approx(1220/1500)


def test_excel_still_uses_theme(budget,tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    budget.set_tokens({"accent":"#186045","summary_bg":"#d5f3e4"})
    if isinstance(budget, PowerGrid):
        source = budget.export_excel(tmp_path/"palette.xlsx", config=ExcelExportConfig(open_file=False))
    else:
        source = BytesIO(budget.export_excel_bytes(config=TreeExcelExportConfig()))
    sheet = openpyxl.load_workbook(source).active
    cell = sheet.cell(sheet.max_row,4)
    assert cell.fill.fgColor.rgb.endswith("D5F3E4")
    assert cell.value == pytest.approx(1220/1500)
