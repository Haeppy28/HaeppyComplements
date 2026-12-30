import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")


from io import BytesIO


def sheet(grid, **kwargs):
    return openpyxl.load_workbook(BytesIO(grid.export_excel_bytes(config=Config(**kwargs)))).active


def test_file(grid,tmp_path,monkeypatch):
    from haeppycomplements.powergrid.features import excel_export
    opened = []
    monkeypatch.setattr(excel_export,"open_excel_file",opened.append)
    path = tmp_path/"demo.xlsx"
    assert grid.export_excel(path)==str(path)
    assert opened==[str(path)]
    assert openpyxl.load_workbook(path).active["C8"].value==17


def test_literal(grid):
    grid.update_node("101",text="=1+1")
    c = sheet(grid)["A4"]
    assert c.data_type=="s" and c.value=="=1+1"
