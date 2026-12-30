from test_htg_lazy_provider import lazy, page, connect
import pytest


from io import BytesIO
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig
openpyxl=pytest.importorskip("openpyxl")


def test_export(lazy):
    calls=connect(lazy)
    data=lazy.export_excel_bytes(config=TreeExcelExportConfig(data_source="provider",scope="leaves",include_path=True))
    sheet=openpyxl.load_workbook(BytesIO(data)).active
    assert sheet.max_row==12 and sheet["C12"].value==30
    assert len(calls)==2 and lazy.loaded_count()==0


def test_function(lazy,qtbot):
    lazy.set_data_provider(page)
    with qtbot.waitSignal(lazy.exportBytesReady,timeout=5000) as event:
        lazy.export_excel_async(as_bytes=True,config=TreeExcelExportConfig(data_source="provider",include_formulas=True))
    sheet=openpyxl.load_workbook(BytesIO(event.args[0])).active
    assert sheet["B2"].value=="=SUM(B3:B7)"
    assert lazy.loaded_count()==0


def test_async_signal_provider(lazy,qtbot):
    from PySide6.QtCore import QTimer
    def receive(r):
        assert r.purpose=="export"
        QTimer.singleShot(5,lambda:lazy.provide_data(r.request_id,page(r)))
    lazy.loadRequested.connect(receive)
    with qtbot.waitSignal(lazy.exportBytesReady,timeout=5000) as event:
        lazy.export_excel_async(as_bytes=True,config=TreeExcelExportConfig(data_source="provider"))
    sheet=openpyxl.load_workbook(BytesIO(event.args[0])).active
    assert sheet["B14"].value==30 and not lazy.loaded_count()


def test_pending_edits_block_export(lazy,qtbot):
    connect(lazy)
    lazy.load_children("A")
    lazy.set_cell_value("A-0","v",90)
    with qtbot.waitSignal(lazy.exportFailed):
        assert lazy.export_excel_bytes(config=TreeExcelExportConfig(data_source="provider")) is None
