from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook


def test_literal_and_open(qapp,tmp_path,monkeypatch):
    opened = []
    monkeypatch.setattr("haeppycomplements.powergrid.features.excel_export.open_excel_file",opened.append)
    g = PowerGrid([ColumnDef("name"),ColumnDef("v",type="number",summary="sum")],
                  [["=1+1",1]],summary=True,excel_config=ExcelExportConfig(sheet_name="Datos"))
    path = g.export_excel(tmp_path/"sample.xlsx")
    assert opened == [path]
    ws = load_workbook(path)["Datos"]
    assert ws["A2"].data_type == "s" and ws["A2"].value == "=1+1"
    assert ws["B3"].value == "=SUM(B2:B2)"
