"""Interactive PowerGrid conditional formatting example."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout

from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def build_demo(ui, tabs, preview, panel, label):
    tabs.addTab(QLabel("Cumplimiento: ventas / meta. El límite inferior es configurable.\n"
                       "El ajuste se compara con cero."), "Propiedades")
    tabs.addTab(QLabel("Cambia el umbral a 90 % y observa la fila de Juan Ruiz.\n"
                       "Ordena por ajuste para agrupar los valores negativos."), "Ejemplo")
    layout = QVBoxLayout(preview)
    layout.setContentsMargins(0, 20, 0, 0)
    layout.setSpacing(16)
    outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
    card = panel(layout, padding=16, style=outline)
    heading = QHBoxLayout()
    card.addLayout(heading)
    label(heading, "Cumplimiento de metas", "font-size:20px;font-weight:600;")
    heading.addStretch()
    label(heading, "Alerta por debajo de", "color:#52657e;font-size:14px;")
    ui.limit = QSpinBox()
    ui.limit.setRange(0, 100)
    ui.limit.setValue(80)
    ui.limit.setSuffix(" %")
    ui.limit.setStyleSheet("QSpinBox{color:#173663;padding:6px 10px;border:1px solid #bccde2;border-radius:5px;}")
    ui.limit.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
    ui.limit.setAlignment(Qt.AlignCenter)
    for sign, action in (("−", ui.limit.stepDown), ("+", ui.limit.stepUp)):
        button = QPushButton(sign)
        button.setFixedSize(32, 32)
        button.setStyleSheet("color:#2563eb;background:#eef4ff;border-radius:5px;font-size:19px;")
        button.clicked.connect(action)
        heading.addWidget(button)
        if sign == "−":
            heading.addWidget(ui.limit)
    source = [
        ("Ana López", 3000000, 3450000, 120000),
        ("Juan Ruiz", 4000000, 3400000, -75000),
        ("Luis Díaz", 2500000, 1800000, -125000),
        ("María Pérez", 5000000, 5000000, 90000),
        ("Diana Gil", 3000000, 2400000, 0),
        ("Carlos Ríos", 4000000, 2600000, 0),
    ]
    ui.grid = PowerGrid([
        ColumnDef("name", "Asesor", width=190, is_key=True),
        ColumnDef("goal", "Meta", type="number", width=165, format="$ #,##0"),
        ColumnDef("sales", "Ventas", type="number", width=165, format="$ #,##0"),
        ColumnDef("ratio", "Cumplimiento", type="number", width=184, format="0.00 %"),
        ColumnDef("delta", "Ajuste", type="number", stretch=True, format="$ #,##0"),
    ], rows=[[n, g, s, s/g, d] for n, g, s, d in source], zebra=False, row_height=47,
       tokens={"font_size": "11pt"}, conditional_rules=[
           ConditionalRule("low_goal", "ratio", "lt", .80,
                           ConditionalStyle("#8a4d00", "#fff2d6", bold=True)),
           ConditionalRule("goal_reached", "ratio", "ge", 1,
                           ConditionalStyle("#096645", "#dcf6eb", bold=True)),
           ConditionalRule("negative", "delta", "lt", 0,
                           ConditionalStyle("#b42337", "#ffe7e9", bold=True)),
       ])
    card.addWidget(ui.grid, 1)
    counts = label(card, "", "font-size:14px;color:#52657e;")
    controls = panel(layout, True, 16, outline)
    label(controls, "Reglas activas", "font-weight:600;")
    controls.addStretch()
    ui.low, ui.high, ui.debit = QCheckBox(), QCheckBox("Meta alcanzada"), QCheckBox("Ajuste negativo")

    def update():
        ui.low.setText(f"Menos del {ui.limit.value()} %")
        count = ui.grid.visible_row_count()
        parts = [f"{count} de {len(source)} registros"]
        if ui.low.isChecked():
            parts.append(f"{len(ui.grid.matching_rows('low_goal'))} bajo el umbral")
        if ui.high.isChecked():
            parts.append(f"{len(ui.grid.matching_rows('goal_reached'))} con meta alcanzada")
        if ui.debit.isChecked():
            parts.append(f"{len(ui.grid.matching_rows('negative'))} con ajuste negativo")
        counts.setText("    ·    ".join(parts))

    for toggle, color, name in [(ui.low, "#8a4d00", "low_goal"),
                                (ui.high, "#096645", "goal_reached"),
                                (ui.debit, "#b42337", "negative")]:
        toggle.setChecked(True)
        toggle.setStyleSheet(f"color:{color};spacing:7px;padding:4px 10px;")
        controls.addWidget(toggle)
        toggle.toggled.connect(lambda enabled, rule=name: ui.grid.update_rule(rule, enabled=enabled))
    ui.limit.valueChanged.connect(lambda value: ui.grid.update_rule("low_goal", value=value / 100))
    ui.grid.rulesChanged.connect(update)
    ui.grid.filtersChanged.connect(update)
    layout.setStretch(0, 1)
    update()
