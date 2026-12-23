import pytest
import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from haeppycomplements.powergrid import ColumnDef, PowerGrid


@pytest.fixture
def grid():
    app = QApplication.instance() or QApplication([])
    widget = PowerGrid(
        [ColumnDef("k", "Clave", is_key=True, width=100),
         ColumnDef("v", "Valor", type="number", width=120, editable=True),
         ColumnDef("t", "Texto", width=120, editable=True)],
        [{"k": "a", "v": 5, "t": "x"}, {"k": "b", "v": 6, "t": "y"}],
        editable=True, track_changes=True)
    widget.resize(500, 300)
    widget.show()
    app.processEvents()
    yield widget
    if shiboken6.isValid(widget):
        widget.close()


def open_editor(grid, row, column):
    table = grid.table_view
    index = table.model().index(row, column)
    table.setCurrentIndex(index)
    table.edit(index)
    QApplication.processEvents()
    editor = next(e for e in table.viewport().findChildren(QLineEdit) if e.isVisible())
    return index, editor


def test_escape_closes_the_editor_and_keeps_pending_changes(grid):
    model = grid.table_view.model()
    model.setData(model.index(0, 1), 9)
    index, editor = open_editor(grid, 1, 1)
    editor.setText("7")
    QTest.keyClick(editor, Qt.Key.Key_Escape)
    QApplication.processEvents()
    assert index.data(Qt.ItemDataRole.EditRole) == "6"
    assert [(c.row_key, c.column) for c in grid.get_changes()] == [("a", "v")]


@pytest.mark.parametrize("column", [1, 2])
def test_editor_fills_the_cell(grid, column):
    index, editor = open_editor(grid, 0, column)
    assert editor.geometry() == grid.table_view.visualRect(index)


def test_table_can_be_destroyed_before_the_grid(grid):
    shiboken6.delete(grid.table_view)


def test_revert_changes_still_restores_everything(grid):
    model = grid.table_view.model()
    model.setData(model.index(0, 1), 9)
    grid.revert_changes()
    assert grid.get_changes() == []
