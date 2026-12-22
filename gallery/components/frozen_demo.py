"""PG-05 · Columnas congeladas."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def columns():
    def money(key, title, width=158):
        return ColumnDef(key, title, type="number", format="$ #,##0", width=width, summary="sum")

    return [
        ColumnDef("id", "Código", width=110, is_key=True, summary="count"),
        ColumnDef("name", "Asesor", width=185),
        ColumnDef("region", "Regional", width=132),
        ColumnDef("company", "Empresa", width=141),
        money("goal", "Meta"),
        money("sales", "Ventas"),
        ColumnDef("ratio", "Cumplimiento", width=152, type="number", format="0.00 %"),
        money("fee", "Comisión", 156),
        money("bonus", "Bono", 135),
        money("adjustment", "Ajuste", 133),
        money("net", "Total a pagar", 165),
    ]


def rows():
    records = [
        ("Ana López", "Norte", "Andina", 3000000, 3450000, 80000, 0),
        ("Juan Ruiz", "Sur", "Horizonte", 4000000, 3400000, 0, -15000),
        ("Luis Díaz", "Centro", "Andina", 2500000, 1800000, 0, -10000),
        ("María Pérez", "Norte", "Andina", 5000000, 5000000, 120000, 0),
        ("Diana Gil", "Sur", "Andina", 3000000, 2400000, 0, 0),
        ("Carlos Ríos", "Centro", "Horizonte", 4000000, 2600000, 0, 15000),
        ("Laura Mejía", "Norte", "Horizonte", 3000000, 2750000, 0, 0),
        ("Pedro Silva", "Norte", "Andina", 2000000, 2100000, 50000, 0),
        ("Sofía Castro", "Norte", "Horizonte", 2500000, 2900000, 80000, 0),
        ("Rosa Luna", "Sur", "Andina", 2000000, 2350000, 50000, 0),
        ("Jorge Peña", "Centro", "Andina", 3000000, 3450000, 90000, 0),
        ("Sara Vélez", "Sur", "Horizonte", 4000000, 3780000, 0, 0),
    ]
    result = []
    for code, (name, area, company, goal, sales, bonus, delta) in enumerate(records, 101):
        fee = sales // 20
        result.append([f"A-{code}", name, area, company, goal, sales, sales / goal,
                       fee, bonus, delta, fee + bonus + delta])
    return result


def build_frozen(self, tabs, page, panel, label):
    self.tabs.addTab(QLabel("Clic derecho en un encabezado para congelar o descongelar."), "Propiedades")
    self.tabs.addTab(QLabel("Pulsa Final para consultar el pago sin perder de vista al asesor."), "Ejemplo")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 20, 0, 0)
    layout.setSpacing(16)
    outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
    card = panel(layout, padding=16, style=outline)
    heading = QHBoxLayout()
    card.addLayout(heading)
    label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
    heading.addStretch()
    label(heading, "Columnas fijas", "font-size:14px;color:#52657e;")
    self.choice = QComboBox()
    self.choice.addItems(["Ninguna", "Primera columna", "Primeras 2 columnas", "Primeras 3 columnas"])
    self.choice.setCurrentIndex(2)
    self.choice.setStyleSheet("QComboBox{min-width:155px;padding:7px 12px;color:#163560;"
                              "background:white;border:1px solid #c5d4e9;border-radius:6px;}")
    heading.addWidget(self.choice)
    grid = PowerGrid(columns(), rows(), summary=True, row_height=41, zebra=False,
                     tokens={"font_size": "11pt"}, frozen_count=2)
    self.grid = grid
    choice = self.choice
    card.addWidget(grid, 1)
    controls = panel(layout, True, 13, outline)
    status = label(controls, "", "color:#52657e;font-size:14px;")
    controls.addStretch()
    bar = grid.table_view.horizontalScrollBar()
    for title, action in [("←  Inicio", lambda: bar.setValue(0)),
                          ("Final  →", lambda: bar.setValue(bar.maximum()))]:
        btn = QPushButton(title)
        btn.setStyleSheet("QPushButton{background:white;color:#205bc4;padding:6px 13px;"
                          "border:1px solid #cedbee;border-radius:6px;}"
                          "QPushButton:hover{background:#eff6ff;}")
        btn.clicked.connect(action)
        controls.addWidget(btn)
    layout.setStretch(0, 1)

    def sync(*_):
        visible, _ = grid.column_counts()
        limit = sum(grid.can_freeze_until(k) for k in grid.column_keys())
        count = grid.frozen_count()
        choice.blockSignals(True)
        while choice.count() > limit + 1:
            choice.removeItem(choice.count() - 1)
        while choice.count() <= limit:
            n = choice.count()
            choice.addItem("Primera columna" if n == 1 else f"Primeras {n} columnas")
        choice.setCurrentIndex(count)
        choice.blockSignals(False)
        frozen = "1 columna fija" if count == 1 else f"{count} columnas fijas"
        status.setText(f"{grid.visible_row_count()} de {grid.row_count()} registros"
                       f"     ·     {frozen}     ·     {visible-count} desplazables")

    choice.currentIndexChanged.connect(grid.set_frozen_count)
    grid.frozenColumnsChanged.connect(sync)
    grid.stateChanged.connect(sync)
    grid.filtersChanged.connect(sync)
    bar.rangeChanged.connect(sync)
    QTimer.singleShot(0, sync)
