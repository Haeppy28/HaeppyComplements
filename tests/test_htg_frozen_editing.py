from test_htg_editing import editable
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit


def test_edit_in_fixed_view(editable,qtbot):
    g = editable
    g.set_frozen_count(2)
    g.show()
    fixed = g._frozen_view
    idx = g.model.at(g.get_node("a")).siblingAtColumn(1)
    fixed.setCurrentIndex(idx)
    fixed.edit(idx)
    editor = fixed.viewport().findChild(QLineEdit)
    assert editor is not None
    editor.setText("47")
    qtbot.keyClick(editor,Qt.Key_Return)
    qtbot.waitUntil(lambda:g.current_value("a","share")==47)
    assert g.view.currentIndex() == idx
    g.revert_changes()
    assert g.current_value("a","share") == 20
