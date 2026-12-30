from test_htg_api import grid
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest


def test_click(grid,qapp):
    changes=[]
    grid.cellClicked.connect(lambda *args:changes.append(args))
    grid.set_checkable(True)
    grid.show()
    qapp.processEvents()
    idx=grid.model.at(grid.get_node("101")).siblingAtColumn(2)
    QTest.mouseClick(grid.view.viewport(),Qt.LeftButton,Qt.NoModifier,grid.view.visualRect(idx).center())
    assert changes==[(grid.get_node("101"),"amount",20)]
    assert not grid.get_checked_ids()


def test_filter_signal(grid):
    events=[]
    grid.filtersChanged.connect(lambda:events.append(grid.summary_value("amount")))
    grid.set_filter("amount","lt","0")
    grid.clear_filters()
    assert events==["-5","17"]
