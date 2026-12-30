import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")


def test_memory(grid,tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    values=[]
    grid.exportBytesReady.connect(values.append)
    data=grid.export_excel_bytes()
    assert data.startswith(b"PK") and values==[data]
    assert not list(tmp_path.iterdir())
