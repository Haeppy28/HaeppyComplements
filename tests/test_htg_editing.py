import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from haeppycomplements.haeppytreegrid import HaeppyTreeGrid, TreeNode, ColumnDef


@pytest.fixture
def editable(qapp):
    columns = [ColumnDef("name"), ColumnDef("share",type="number",editable=True,
               minimum=0,maximum=100,required=True,summary="sum",format="#,##0"),
               ColumnDef("amount",type="number",editable=True),
               ColumnDef("total",type="number")]
    grid = HaeppyTreeGrid(columns,editable=True,track_changes=True)
    def leaf(key, share):
        return TreeNode(key,key,data={"share":share,"amount":1})
    grid.set_nodes([TreeNode("root","Raíz",[
        TreeNode("north","Norte",[leaf("a",20),leaf("b",30)],expanded=True),
        TreeNode("south","Sur",[leaf("c",50)],expanded=True)],expanded=True)])
    grid.resize(640,400)
    yield grid
    grid.close()
    grid.deleteLater()


def test_escape_and_geometry(editable,qapp):
    g = editable
    g.show()
    g.set_cell_value("a","share",25)
    i = g.model.at(g.get_node("b")).siblingAtColumn(1)
    g.view.setCurrentIndex(i)
    g.view.edit(i)
    qapp.processEvents()
    editor = next(e for e in g.view.viewport().findChildren(QLineEdit) if e.isVisible())
    assert editor.geometry()==g.view.visualRect(i)
    editor.setText("10")
    QTest.keyClick(editor,Qt.Key_Escape)
    qapp.processEvents()
    assert g.current_value("b","share")==30
    assert len(g.get_changes())==1


def test_permissions(editable):
    g = editable
    assert not g.set_cell_value("north","share",5)
    assert not g.set_cell_value("a","total",5)
    g.column_def("share").editable_if = lambda row: row["share"]<30
    assert not g.set_cell_value("c","share",10)
    assert g.set_cell_value("a","share",10)
    g.set_editable(False)
    assert not g.set_cell_value("b","amount",8)


def test_commit_via_keyboard(editable,qapp):
    g = editable
    g.show()
    idx = g.model.at(g.get_node("a")).siblingAtColumn(1)
    g.view.setCurrentIndex(idx)
    QTest.keyClick(g.view,Qt.Key_F2)
    qapp.processEvents()
    editor = next(e for e in g.view.viewport().findChildren(QLineEdit) if e.isVisible())
    editor.setText("12,5")
    QTest.keyClick(editor,Qt.Key_Return)
    qapp.processEvents()
    assert g.current_value("a","share")==12.5
