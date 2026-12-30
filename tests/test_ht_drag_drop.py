from haeppycomplements.haeppytree import HaeppyTree, TreeNode


def sample():
    tree = HaeppyTree(drag_drop=True)
    tree.set_nodes([TreeNode("r", "Raíz", [TreeNode("a", "López", checked=True),
                                          TreeNode("b", "Bruno")])])
    return tree


def test_reorder_transfer_and_veto(qapp):
    t = sample()
    t.add_node(TreeNode("d","Destino",droppable=True),"r")
    rejected, moved = [], []
    t.moveRejected.connect(lambda *args: rejected.append(args))
    t.nodeMoved.connect(lambda *args: moved.append(args))
    assert t.move_node("a","r",1)
    assert t.get_children("r")[1].id == "a"
    assert not t.move_node("d","d")
    t.set_move_validator(lambda n,p,i: False)
    assert not t.move_node("a","d")
    t.set_move_validator(None)
    assert t.move_node("a","d")
    assert t.get_parent("a").checked
    assert len(moved)==2 and len(rejected)==2
    t.search("a")
    assert not t.move_node("a","r")
    t.clear_search()
    assert not t.move_node("r","d")


def test_drop_positions(qapp):
    t = sample()
    t.resize(400,300)
    t.show()
    t.expand_all()
    qapp.processEvents()
    rect = t.view.visualRect(t.model.at(t.get_node("b")))
    assert t.view.destination(rect.bottomLeft(),t.get_node("a")) == (t.get_node("r"),1)
    t.close()


def test_drop_event_with_validator(qapp):
    from PySide6.QtCore import QMimeData, Qt, QPointF
    from PySide6.QtGui import QDropEvent

    t = sample()
    t.add_node(TreeNode("dest","Destino",droppable=True),"r")
    t.resize(400,300)
    t.show()
    t.expand_all()
    qapp.processEvents()

    class LocalDrop(QDropEvent):
        def source(self):
            return t.view

    pos = t.view.visualRect(t.model.at(t.get_node("dest"))).center()
    mime = QMimeData()
    mime.setText("a")
    event = LocalDrop(QPointF(pos),Qt.MoveAction,mime,Qt.LeftButton,Qt.NoModifier)
    t.set_move_validator(lambda n,p,i: False)
    t.view.dropEvent(event)
    assert not event.isAccepted()
    t.set_move_validator(None)
    t.view.dropEvent(event)
    assert event.isAccepted() and t.get_parent("a").id == "dest"
    t.close()
