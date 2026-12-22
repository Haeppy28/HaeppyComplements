"""Dos niveles con un grupo de identificación y otro de resultados."""
from PySide6.QtWidgets import QApplication

from haeppycomplements.powergrid import ColumnDef, HeaderConfig, HeaderGroup, PowerGrid


def demo():
    columns = [ColumnDef("name", "Asesor", width=190), ColumnDef("area", "Regional", width=140),
               ColumnDef("goal", "Meta", type="number", format="$ #,##0", width=145),
               ColumnDef("sales", "Ventas", type="number", format="$ #,##0", stretch=True)]
    config = HeaderConfig([
        HeaderGroup("team", "Equipo", ["name", "area"]),
        HeaderGroup("results", "Resultados", ["goal", "sales"]),
    ])
    grid = PowerGrid(columns, [["Ana López", "Norte", 3000000, 3450000],
                               ["Luis Díaz", "Centro", 2500000, 1800000]],
                     header_config=config)
    grid.resize(660, 340)
    grid.setWindowTitle("Resultados comerciales")
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
