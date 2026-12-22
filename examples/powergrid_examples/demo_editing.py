"""Edite los nombres y confirme o deshaga los cambios en memoria."""
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget
from haeppycomplements.powergrid import ColumnDef, PowerGrid


def demo():
    window = QWidget()
    window.setWindowTitle("PowerGrid · Seguimiento de cambios")
    layout = QVBoxLayout(window)
    grid = PowerGrid([
        ColumnDef("id", "Código", is_key=True),
        ColumnDef("name", "Nombre", editable=True, stretch=True),
        ColumnDef("active", "Activo", type="checkbox"),
    ], [[101, "Ana", True], [102, "Juan", False]], editable=True, track_changes=True)
    layout.addWidget(grid)
    status = QLabel("Sin modificaciones")
    grid.changesChanged.connect(
        lambda rows, cells: status.setText(f"Filas modificadas: {rows} · Celdas: {cells}"))
    layout.addWidget(status)
    for title, action in [("Confirmar en memoria", grid.accept_changes),
                          ("Deshacer todo", grid.revert_changes)]:
        button = QPushButton(title)
        button.clicked.connect(action)
        layout.addWidget(button)
    window.resize(580, 320)
    return window


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
