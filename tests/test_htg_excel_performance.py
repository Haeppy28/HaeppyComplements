import pytest
from test_htg_api import grid
from haeppycomplements.haeppytreegrid import TreeExcelExportConfig as Config
openpyxl = pytest.importorskip("openpyxl")


def test_10000_records(grid):
    from haeppycomplements.haeppytreegrid import TreeNode
    grid.set_nodes([TreeNode(str(i),str(i),data={"amount":i}) for i in range(10000)])
    progress=[]
    grid.exportProgress.connect(lambda i,n:progress.append((i,n)))
    data=grid.export_excel_bytes(config=Config(block_size=2000))
    assert data and progress[-1]==(10000,10000) and len(progress)==6
