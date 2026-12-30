from test_htg_api import grid


def test_drag_across_zones(grid, qapp):
    from types import SimpleNamespace
    grid.set_drag_drop(True)
    grid.show()
    qapp.processEvents()
    fixed = grid._frozen_view
    event = SimpleNamespace(source=lambda:fixed)
    assert grid.view._local_drag(event)
    assert fixed._local_drag(SimpleNamespace(source=lambda:grid.view))
    assert not fixed._local_drag(SimpleNamespace(source=lambda:None))
    grid.sort_by("code","asc")
    assert not fixed.dragEnabled() and not grid.view.dragEnabled()
    grid.sort_by("code",None)
    assert fixed.dragEnabled() and grid.view.dragEnabled()


def test_drop_from_fixed_to_scrollable(grid, qapp):
    from PySide6.QtCore import QMimeData, Qt, QPointF
    from PySide6.QtGui import QDropEvent

    class Drop(QDropEvent):
        def source(self):
            return grid._frozen_view

    grid.set_drag_drop(True)
    grid.show()
    qapp.processEvents()
    target = grid.model.at(grid.get_node("b")).siblingAtColumn(1)
    pos = grid.view.visualRect(target).center()
    mime = QMimeData()
    mime.setText("101")
    event = Drop(QPointF(pos),Qt.MoveAction,mime,Qt.LeftButton,Qt.NoModifier)
    grid.view.dropEvent(event)
    assert event.isAccepted()
    assert grid.get_parent("101").id == "b"
    assert grid.undo_move()
    assert grid.get_parent("101").id == "a"
