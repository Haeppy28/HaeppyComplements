"""Dos vistas en memoria. La aplicación asigna los ID y muestra el selector."""
from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QVBoxLayout, QWidget

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def demo():
    window = QWidget()
    window.setWindowTitle("PowerGrid · Vistas en memoria")
    layout = QVBoxLayout(window)
    selector = QComboBox()
    layout.addWidget(selector)
    grid = PowerGrid([ColumnDef("name", "Asesor", width=180),
                      ColumnDef("region", "Regional", stretch=True)],
                     [["Juan", "Sur"], ["Ana", "Norte"], ["María", "Norte"]])
    layout.addWidget(grid)

    general = grid.create_view("General")
    grid.set_filter("region", "eq", "Norte")
    grid.sort_by("name", "asc")
    north = grid.create_view("Regional Norte", default=True)
    general["id"], north["id"] = 1, 2
    grid.set_views([general, north])
    for view in grid.get_views():
        selector.addItem(view["name"], view["id"])
    grid.apply_default_view()
    selector.setCurrentIndex(selector.findData(grid.current_view_id()))
    selector.currentIndexChanged.connect(lambda i: grid.apply_view(selector.itemData(i)))
    restore = QPushButton("Restaurar la vista actual")
    restore.setEnabled(False)
    restore.clicked.connect(grid.revert_view)
    grid.viewDirtyChanged.connect(restore.setEnabled)
    layout.addWidget(restore)
    window.resize(560, 350)
    return window


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
