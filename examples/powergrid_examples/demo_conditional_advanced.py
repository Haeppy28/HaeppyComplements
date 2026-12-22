"""Reglas de fila, comparaciones entre columnas y una condición personalizada."""
from PySide6.QtWidgets import QApplication, QCheckBox, QVBoxLayout, QWidget
from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def demo():
    window = QWidget()
    window.setWindowTitle("PowerGrid · Cumplimiento de metas")
    layout = QVBoxLayout(window)
    grid = PowerGrid([
        ColumnDef("name", "Asesor", width=180),
        ColumnDef("goal", "Meta", type="number", width=160, editable=True),
        ColumnDef("sales", "Ventas", type="number", stretch=True, editable=True),
    ], [["Ana", 100, 110], ["Juan", 100, 85], ["María", 100, 60]],
        editable=True, conditional_rules=[
            ConditionalRule("below", "sales", "lt", compare_column="goal", target="row",
                            style=ConditionalStyle(background="#fff2d6", foreground="#8a4d00")),
            ConditionalRule("critical", "sales", "custom", priority=10,
                            condition=lambda value, row: value < row["goal"] * .8,
                            style=ConditionalStyle(foreground="#b42337", bold=True)),
        ])
    layout.addWidget(grid)
    toggle = QCheckBox("Resaltar toda la fila cuando las ventas estén por debajo de la meta")
    toggle.setChecked(True)
    toggle.toggled.connect(lambda enabled: grid.update_rule("below", enabled=enabled))
    layout.addWidget(toggle)
    window.resize(660, 300)
    return window


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
