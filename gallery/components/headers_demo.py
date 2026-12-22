"""PG-06 · Encabezados multinivel."""
from PySide6.QtWidgets import QComboBox, QLabel

from haeppycomplements.powergrid import HeaderConfig, HeaderGroup
from .frozen_demo import build_frozen


def commission_headers():
    return HeaderConfig([
        HeaderGroup("team", "Equipo", children=[
            HeaderGroup("identity", "Identificación", ["id", "name"])]),
        HeaderGroup("business", "Gestión comercial", children=[
            HeaderGroup("assignment", "Asignación", ["region", "company"]),
            HeaderGroup("results", "Resultados", ["goal", "sales", "ratio"])]),
        HeaderGroup("settlement", "Liquidación", children=[
            HeaderGroup("income", "Ingresos", ["fee", "bonus"]),
            HeaderGroup("payment", "Pago", ["adjustment", "net"])]),
    ])


def build_headers(window, tabs, page, panel, label):
    build_frozen(window, tabs, page, panel, label)
    grid = window.grid
    for view in (grid.table_view, grid._frozen_view):
        view.verticalHeader().setDefaultSectionSize(38)
    grid.set_header_config(commission_headers())
    tabs.widget(1).setText("Elige de uno a tres niveles. Los filtros permanecen bajo los títulos de columna.")
    tabs.widget(2).setText("Pulsa Final para ver Liquidación. Mueve Bono después de Ajuste y observa los grupos.")
    heading = grid.parentWidget().layout().itemAt(0).layout()
    levels_label = QLabel("Niveles")
    levels_label.setStyleSheet("font-size:14px;color:#52657e;")
    heading.insertWidget(2, levels_label)
    levels = QComboBox()
    levels.addItems(["1", "2", "3"])
    levels.setCurrentIndex(grid.header_levels() - 1)
    levels.setStyleSheet(window.choice.styleSheet().replace("155px", "42px"))
    heading.insertWidget(3, levels)
    heading.insertSpacing(4, 12)
    levels_label.setBuddy(levels)
    levels.currentIndexChanged.connect(lambda i: grid.set_header_levels(i + 1))
    window.levels = levels
