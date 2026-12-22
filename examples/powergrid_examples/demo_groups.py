"""Agrupación simple y barra de resumen de PowerGrid."""
from PySide6.QtWidgets import QApplication

from haeppycomplements.powergrid import ColumnDef, GroupConfig, PowerGrid


def demo():
    grid = PowerGrid([
        ColumnDef("name", "Asesor", width=210, summary="count"),
        ColumnDef("region", "Regional", width=155),
        ColumnDef("sales", "Ventas", type="number", format="$ #,##0",
                  stretch=True, editable=True, summary="sum"),
    ], [["Ana", "Norte", 3450000], ["Luis", "Centro", 1800000],
        ["María", "Norte", 5000000]], editable=True, summary=True,
        grouping=GroupConfig(["region"], subtotals={"sales": "sum"}))
    grid.setWindowTitle("Ventas por regional")
    grid.resize(640, 360)
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
