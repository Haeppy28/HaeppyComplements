"""PowerGrid grouping controls are owned by the gallery."""
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
)
from haeppycomplements.powergrid import ColumnDef, GroupConfig, PowerGrid

ROWS = [
    ["Ana López", "Norte", "Andina", 3450000, 172500],
    ["María Pérez", "Norte", "Andina", 5000000, 250000],
    ["Sofía Castro", "Norte", "Horizonte", 2900000, 145000],
    ["Juan Ruiz", "Sur", "Horizonte", 3400000, 170000],
    ["Diana Gil", "Sur", "Andina", 2400000, 120000],
    ["Luis Díaz", "Centro", "Andina", 1800000, 90000],
    ["Carlos Ríos", "Centro", "Horizonte", 2600000, 130000],
    ["Laura Mejía", "Centro", "Horizonte", 2750000, 137500],
    ["Pedro Silva", "Centro", "Andina", 2100000, 105000],
]


def build_groups(self, tabs, page, panel, label):
    tabs.addTab(QLabel("Agrupación por regional, empresa o ambas.\n"
                            "Subtotales de ventas y comisiones sobre registros filtrados."), "Propiedades")
    tabs.addTab(QLabel("Selecciona Regional → Empresa y contrae un grupo.\n"
                            "Filtra por Andina para recalcular los importes."), "Ejemplo")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 20, 0, 0)
    layout.setSpacing(16)
    outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
    card = panel(layout, padding=16, style=outline)
    heading = QHBoxLayout()
    card.addLayout(heading)
    label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
    heading.addStretch()
    label(heading, "Agrupar por", "color:#52657e;font-size:14px;")
    self.group = QComboBox()
    self.group.addItems(["Regional", "Empresa", "Regional → Empresa", "Sin agrupación"])
    self.group.setStyleSheet("QComboBox{background:white;color:#153768;border:1px solid #c1d1e8;"
                             "border-radius:6px;padding:6px 10px;min-width:160px;}")
    heading.addWidget(self.group)
    self.expand = QPushButton("Expandir todo")
    self.collapse = QPushButton("Contraer todo")
    for btn in (self.expand, self.collapse):
        btn.setStyleSheet("QPushButton{color:#1e56bb;background:white;border:1px solid #cbd8ea;"
                          "border-radius:6px;padding:7px 11px;} QPushButton:hover{background:#eff6ff;}"
                          "QPushButton:disabled{color:#8998ad;}")
        heading.addWidget(btn)
    self.grid = PowerGrid([
        ColumnDef("name", "Asesor", width=201, summary="count"),
        ColumnDef("region", "Regional", width=148),
        ColumnDef("company", "Empresa", width=164),
        ColumnDef("sales", "Ventas", type="number", width=185, format="$ #,##0", summary="sum"),
        ColumnDef("fee", "Comisión", type="number", stretch=True, format="$ #,##0", summary="sum"),
    ], rows=ROWS, summary=True, zebra=False, row_height=36, tokens={"font_size": "11pt"})
    card.addWidget(self.grid, 1)
    controls = panel(layout, True, 14, outline)
    self.status = label(controls, "", "color:#52657e;font-size:14px;")
    controls.addStretch()
    self.sub = QCheckBox("Subtotales")
    self.grand = QCheckBox("Barra de resumen")
    for toggle in (self.sub, self.grand):
        toggle.setChecked(True)
        toggle.setStyleSheet("color:#243955;spacing:7px;padding:3px 10px;")
        controls.addWidget(toggle)
    layout.setStretch(0, 1)

    def refresh():
        grid = self.grid
        self.status.setText(f"{grid.visible_row_count()} de {len(ROWS)} registros    ·    "
                            f"{grid.visible_detail_count()} detalles visibles")
        enabled = grid.is_grouped() and grid.visible_row_count() > 0
        self.expand.setEnabled(enabled)
        self.collapse.setEnabled(enabled)
        self.sub.setEnabled(grid.is_grouped())

    def group(index):
        levels = [("region",), ("company",), ("region", "company"), ()][index]
        self.grid.set_grouping(GroupConfig(
            levels=levels, show_subtotals=self.sub.isChecked(),
            subtotals={"sales": "sum", "fee": "sum"},
            count_formatter=lambda n: "1 asesor" if n == 1 else f"{n} asesores",
        ))

    self.grid.groupsRefreshed.connect(refresh)
    self.grid.filtersChanged.connect(refresh)
    self.group.currentIndexChanged.connect(group)
    self.expand.clicked.connect(self.grid.expand_all_groups)
    self.collapse.clicked.connect(self.grid.collapse_all_groups)
    self.sub.toggled.connect(self.grid.set_subtotals_visible)
    self.grand.toggled.connect(self.grid.set_summary_visible)
    self.grid.stateChanged.connect(lambda: self.grand.setChecked(self.grid.summary_visible()))
    group(0)
    self.grid.collapse_group(("Centro",))
