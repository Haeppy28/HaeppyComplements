from io import BytesIO
import pytest
from test_summary_calculations import budget, PowerGrid
from haeppycomplements.powergrid import ExcelExportConfig
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig
openpyxl = pytest.importorskip("openpyxl")


@pytest.mark.parametrize("mode",["typed","display","raw"])
def test_excel(budget,mode,tmp_path):
    budget.set_filter("name","contains","Sur")
    if isinstance(budget,PowerGrid):
        config = ExcelExportConfig(value_mode=mode,open_file=False)
        source = budget.export_excel(tmp_path/"test.xlsx",config=config)
    else:
        source = BytesIO(budget.export_excel_bytes(config=TreeExcelExportConfig(value_mode=mode)))
    sheet = openpyxl.load_workbook(source).active
    cell = sheet.cell(sheet.max_row,4)
    assert cell.value == ("105,00 %" if mode=="display" else 1.05)
    if mode=="typed":
        assert cell.number_format.endswith("0.00%")
