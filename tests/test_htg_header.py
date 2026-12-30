from test_htg_api import grid
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt


def test_editor(grid):
    grid.show()
    editor = grid._header.editor(2)
    editor.set_operator("lt")
    QTest.keyClicks(editor.edit,"0")
    QTest.keyClick(editor.edit,Qt.Key_Return)
    assert grid.summary_value("amount")=="-5"
    height = grid._header.height()
    grid.set_filters_visible(False)
    assert grid._header.height()<height
    grid.set_filters_visible(True)
    assert grid._header.height()==height
