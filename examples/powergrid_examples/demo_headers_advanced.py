"""Tres niveles y dos columnas fijas. Doble clic en un grupo para cambiar su color."""
from PySide6.QtWidgets import QApplication

from haeppycomplements.powergrid import (
    ColumnDef, HeaderConfig, HeaderGroup, HeaderStyle, PowerGrid,
)


def demo():
    def amount(key, title):
        return ColumnDef(key, title, type="number", format="$ #,##0", width=160, summary="sum")

    columns = [ColumnDef("id", "Código", width=110, is_key=True),
               ColumnDef("name", "Asesor", width=180),
               amount("goal", "Meta"), amount("sales", "Ventas"),
               amount("commission", "Comisión"), amount("bonus", "Bono")]
    config = HeaderConfig([
        HeaderGroup("team", "Equipo", children=[
            HeaderGroup("identity", "Identificación", ["id", "name"])]),
        HeaderGroup("month", "Liquidación mensual", children=[
            HeaderGroup("results", "Resultados", ["goal", "sales"]),
            HeaderGroup("pay", "Ingresos", ["commission", "bonus"],
                        tooltip="Comisión por ventas y bono del mes")]),
    ], heights={1: 34, 2: 28}, styles={1: HeaderStyle(bold=True, font_size=15)})
    grid = PowerGrid(columns, [
        ["A-101", "Ana López", 3000000, 3450000, 172500, 80000],
        ["A-102", "Juan Ruiz", 4000000, 3400000, 170000, 0],
    ], header_config=config, frozen_count=2, summary=True)

    def highlight(group):
        style = HeaderStyle(background="#d1fae5", foreground="#065f46", bold=True)
        grid.set_header_style(group.key, None if group.style else style)

    grid.headerGroupDoubleClicked.connect(highlight)
    grid.resize(780, 390)
    grid.setWindowTitle("Liquidación mensual · Doble clic para resaltar un encabezado")
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
