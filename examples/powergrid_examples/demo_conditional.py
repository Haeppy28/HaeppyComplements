"""Cambiar el ajuste con doble clic para actualizar su color."""
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def demo():
    grid = PowerGrid([
        ColumnDef("name", "Asesor", width=200),
        ColumnDef("amount", "Ajuste", type="number", format="$ #,##0", editable=True, stretch=True),
    ], [["Ana", 50000], ["Luis", -25000], ["Diana", 0]], editable=True,
        conditional_rules=[
            ConditionalRule("negative", "amount", "lt", 0,
                            style=ConditionalStyle(foreground="#b42337", background="#ffe7e9", bold=True)),
        ])
    grid.setWindowTitle("PowerGrid · Ajustes negativos")
    grid.resize(500, 260)
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
