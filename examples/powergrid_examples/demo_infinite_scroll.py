"""Carga al desplazar. Usar --manual para cargar mediante botón."""
import sys
from PySide6.QtWidgets import QApplication

if __package__:
    from .demo_paging_external import demo as external
else:
    from demo_paging_external import demo as external


def demo():
    grid = external("load_more" if "--manual" in sys.argv else "infinite")
    grid.setWindowTitle("Carga diferida")
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
