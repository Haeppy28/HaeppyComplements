"""Editar el asesor, cambiar de página y volver. Ctrl+Z revierte todos los cambios."""
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import QApplication

if __package__:
    from .demo_paging_external import demo as external
else:
    from demo_paging_external import demo as external


def demo():
    grid = external(editable=True)
    grid.setWindowTitle("Edita Asesor · Ctrl+Z para revertir los cambios pendientes")
    grid.changesChanged.connect(lambda rows, cells: grid.setWindowTitle(
        f"{rows} filas modificadas · {cells} cambios · Ctrl+Z para revertir"))
    grid.undo_all = QShortcut(QKeySequence("Ctrl+Z"), grid)
    grid.undo_all.activated.connect(grid.revert_changes)
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
