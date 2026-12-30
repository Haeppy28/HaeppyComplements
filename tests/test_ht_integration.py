from haeppycomplements.haeppytree import HaeppyTree, TreeNode
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest

def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_mouse_and_keyboard(qapp):
    t = sample()
    t.resize(400,260)
    t.show()
    t.expand_all()
    qapp.processEvents()
    rect = t.view.visualRect(t.model.at(t.get_node("b")))
    QTest.mouseClick(t.view.viewport(),Qt.LeftButton,Qt.NoModifier,rect.topLeft()+QPoint(10,17))
    assert t.get_node("r").checked
    QTest.keyClick(t.view,Qt.Key_Space)
    assert not t.get_node("b").checked
    t.close()
