"""Metas por regional y empresa con cumplimiento ponderado."""
from PySide6.QtWidgets import QApplication, QStyle

from haeppycomplements.powergrid import (
    ColumnDef, ConditionalRule, ConditionalStyle, GroupConfig, GroupLevel, GroupStyle, PowerGrid,
)


def weighted(rows):
    goal = sum(row["goal"] for row in rows)
    return sum(row["sales"] for row in rows) / goal if goal else None


def demo():
    rows = [
        dict(name="Ana", area="Norte", company="Andina", sales=85, goal=100),
        dict(name="María", area="Norte", company="Horizonte", sales=240, goal=200),
        dict(name="Juan", area="Sur", company="Horizonte", sales=80, goal=100),
        dict(name="Diana", area="Sur", company="Andina", sales=120, goal=200),
    ]
    for row in rows:
        row["ratio"] = row["sales"] / row["goal"]
    grid = PowerGrid([
        ColumnDef("name", "Asesor", width=215, summary="count"),
        ColumnDef("area", "Regional", width=145),
        ColumnDef("company", "Empresa", width=145),
        ColumnDef("sales", "Ventas", type="number", summary="sum"),
        ColumnDef("goal", "Meta", type="number", summary="sum"),
        ColumnDef("ratio", "Cumplimiento", type="number", format="0.00 %", stretch=True),
    ], rows, summary=True, conditional_rules=[
        ConditionalRule("alert", "ratio", "lt", .85, target="subtotal",
                        style=ConditionalStyle(foreground="#a31629", background="#ffe7e9"))
    ])
    grid.register_subtotal("weighted", weighted)
    style = QApplication.style()
    grid.set_grouping(GroupConfig(
        levels=["area", GroupLevel("company", order="asc", subtotal_position="footer",
                                   style=GroupStyle(background="#f1f5f9", height=34))],
        expanded_icon=style.standardIcon(QStyle.SP_ArrowDown),
        collapsed_icon=style.standardIcon(QStyle.SP_ArrowRight),
        subtotals={"sales": "sum", "goal": "sum", "ratio": weighted},
    ))
    grid.setWindowTitle("Metas por regional y empresa")
    grid.resize(990, 670)
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
