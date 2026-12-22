"""Paginación local sobre una lista ya disponible."""
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid


def demo():
    grid = PowerGrid([ColumnDef("id", "Código", is_key=True),
                      ColumnDef("name", "Asesor", stretch=True),
                      ColumnDef("sales", "Ventas", type="number", summary="sum", width=200)],
                     [[i, f"Asesor {i}", 120000 + i * 1000] for i in range(1, 248)],
                     summary=True, paging=PagingConfig(mode="paged", page_size=10))
    grid.resize(860, 540)
    grid.setWindowTitle("Paginación local")
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
