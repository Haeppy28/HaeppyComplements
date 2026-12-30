import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")


def test_background(grid,qtbot,tmp_path):
    path=tmp_path/"export.xlsx"
    with qtbot.waitSignal(grid.exportFinished,timeout=5000):
        assert grid.export_excel_async(path,open_file=False)
        grid.set_filter("amount","lt","0")
    assert openpyxl.load_workbook(path).active["C8"].value==17


def test_cancel(grid,qtbot,tmp_path):
    path=tmp_path/"existing.xlsx"
    path.write_bytes(b"old")
    grid.exportStarted.connect(lambda *_:grid.cancel_excel_export())
    with qtbot.waitSignal(grid.exportCancelled,timeout=5000):
        grid.export_excel_async(path,open_file=False)
    assert path.read_bytes()==b"old"


def test_async_bytes(grid,qtbot):
    with qtbot.waitSignal(grid.exportBytesReady,timeout=5000) as event:
        grid.export_excel_async(as_bytes=True)
    assert event.args[0].startswith(b"PK")
