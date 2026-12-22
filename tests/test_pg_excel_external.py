from haeppycomplements.powergrid import ColumnDef, PowerGrid, ExcelExportConfig
from openpyxl import load_workbook
from PySide6.QtCore import QEventLoop, QTimer
from haeppycomplements.powergrid import PagingConfig, PageResult, PageError


def external():
    return PowerGrid([ColumnDef("x",type="number")],
                     paging=PagingConfig(mode="paged",source="external",context="demo"))


CONFIG = ExcelExportConfig(scope="filtered",block_size=2,open_file=False)


def test_blocks(qapp,tmp_path):
    g = external()
    loop = QEventLoop()
    requests, finished, errors = [], [], []
    def provider(req):
        requests.append(req)
        g.submit_export_result(PageResult(req.request_id, [[1],[2]] if req.page == 1 else [[3]],3))
    g.exportDataRequested.connect(provider)
    g.exportFinished.connect(finished.append)
    g.exportFinished.connect(loop.quit)
    g.exportFailed.connect(errors.append)
    g.exportFailed.connect(loop.quit)
    path = tmp_path/"out.xlsx"
    assert g.export_excel_async(path,config=CONFIG)
    QTimer.singleShot(5000,loop.quit)
    loop.exec()
    assert not errors and finished == [str(path)]
    assert [(r.context,r.offset) for r in requests] == [("demo",0),("demo",2)]
    assert load_workbook(path).active["A4"].value == 3
    assert g.model.rowCount() == 0


def test_cancel_and_error(qapp,tmp_path):
    g = external()
    requests, cancelled, errors = [], [], []
    g.exportDataRequested.connect(requests.append)
    g.exportCancelled.connect(lambda: cancelled.append(True))
    g.exportFailed.connect(errors.append)
    path = tmp_path/"old.xlsx"
    path.write_bytes(b"original")
    g.export_excel_async(path,config=CONFIG)
    qapp.processEvents()
    g.cancel_export()
    assert cancelled and not g.submit_export_result(PageResult(requests[0].request_id,[],0))
    g.export_excel_async(path,config=CONFIG)
    qapp.processEvents()
    g.submit_export_result(PageError(requests[-1].request_id,"offline"))
    assert errors == ["offline"] and path.read_bytes() == b"original"


def test_cancel_during_write(qapp, tmp_path):
    g = PowerGrid([ColumnDef("x")], [[i] for i in range(2500)])
    path = tmp_path / "previous.xlsx"
    path.write_bytes(b"existing")
    loop = QEventLoop()
    cancelled = []
    g.exportCancelled.connect(lambda: cancelled.append(True))
    g.exportCancelled.connect(loop.quit)
    g.exportProgress.connect(lambda done, total: g.cancel_export())
    assert g.export_excel_async(path, open_file=False)
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    assert cancelled and path.read_bytes() == b"existing"
    assert list(tmp_path.iterdir()) == [path]
