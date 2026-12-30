from test_htg_api import grid
from PySide6.QtCore import Qt


def test_indexes(grid):
    model = grid.model
    i = model.at(grid.get_node("102")).siblingAtColumn(2)
    assert i.data(Qt.UserRole) == "102"
    assert i.data(Qt.EditRole) == -5
    assert i.parent().data() == "Comercial"
    assert model.rowCount(i.parent().siblingAtColumn(1)) == 0


def test_collapse_keeps_leaves(grid):
    grid.collapse_node("a")
    assert [n.id for n in grid.visible_nodes()] == ["root","a","b","201"]
    assert [n.id for n in grid.filtered_leaves()] == ["101","102","201"]
