"""Galería de componentes. --capture guarda la vista para comparación."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
CAPTURE = "--capture" in sys.argv
if CAPTURE:
    if sys.platform == "win32":
        os.environ["QT_QPA_PLATFORM"] = "windows"
    os.environ["QT_SCALE_FACTOR"] = "1"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QTabWidget, QVBoxLayout, QWidget,
)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QCheckBox, QPushButton, QSpinBox, QStyle, QStyleOptionViewItem
from haeppycomplements.powergrid import PowerGrid, ColumnDef
from haeppycomplements.powergrid.core.delegates import GridDelegate


class PreviewPaint(GridDelegate):
    """Solo para comparar los tres estilos de la maqueta."""
    def __init__(self, ui):
        super().__init__(ui.grid.tokens, ui.grid.table_view)
        self.ui = ui

    def paint(self, painter, option, index):
        style = None
        ui = self.ui
        src = ui.grid.proxy.source_row(index.row())
        value = ui.grid.model.get_raw_value(src, index.column())
        if index.column() == 3:
            if value < ui.limit.value()/100 and ui.low.isChecked():
                style = ("#fff2d6", "#8a4d00")
            elif value >= 1 and ui.high.isChecked():
                style = ("#dcf6eb", "#096645")
        if index.column() == 4 and value < 0 and ui.debit.isChecked():
            style = ("#ffe7e9", "#b42337")
        if not style or option.state & QStyle.StateFlag.State_Selected:
            return super().paint(painter, option, index)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        painter.save()
        painter.fillRect(opt.rect.adjusted(0, 0, 0, -1), QColor(style[0]))
        painter.fillRect(opt.rect.left(), opt.rect.bottom(), opt.rect.width(), 1, QColor("#e2e7ee"))
        font = opt.font
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(style[1]))
        painter.drawText(opt.rect.adjusted(10, 0, -10, 0), Qt.AlignRight | Qt.AlignVCenter, opt.text)
        painter.restore()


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
       tokens={"font_size": "11pt"})
    card.addWidget(ui.grid, 1)
    counts = label(card, "", "font-size:14px;color:#52657e;")
    controls = panel(layout, True, 16, outline)
    label(controls, "Reglas activas", "font-weight:600;")
    controls.addStretch()
    ui.low, ui.high, ui.debit = QCheckBox(), QCheckBox("Meta alcanzada"), QCheckBox("Ajuste negativo")

    def update():
        ui.low.setText(f"Menos del {ui.limit.value()} %")
        ui.grid.table_view.viewport().update()
        rows = ui.grid.visible_rows()
        parts = [f"{len(rows)} de {len(source)} registros"]
        if ui.low.isChecked():
            parts.append(f"{sum(r[3] < ui.limit.value()/100 for r in rows)} bajo el umbral")
        if ui.high.isChecked():
            parts.append(f"{sum(r[3] >= 1 for r in rows)} con meta alcanzada")
        if ui.debit.isChecked():
            parts.append(f"{sum(r[4] < 0 for r in rows)} con ajuste negativo")
        counts.setText("    ·    ".join(parts))

    for toggle, color in [(ui.low, "#8a4d00"), (ui.high, "#096645"), (ui.debit, "#b42337")]:
        toggle.setChecked(True)
        toggle.setStyleSheet(f"color:{color};spacing:7px;padding:4px 10px;")
        controls.addWidget(toggle)
        toggle.toggled.connect(update)
    ui.overlay = PreviewPaint(ui)
    for col in (3, 4):
        ui.grid.table_view.setItemDelegateForColumn(col, ui.overlay)
    ui.limit.valueChanged.connect(update)
    ui.grid.filtersChanged.connect(update)
    layout.setStretch(0, 1)
    update()


def label(layout, text, style=""):
    item = QLabel(text)
    item.setStyleSheet("color:#152849; font-size:15px;" + style)
    layout.addWidget(item)
    return item


def panel(parent, horizontal=False, padding=16, style=""):
    box = QFrame()
    box.setObjectName("panel")
    box.setStyleSheet("QFrame#panel {" + style + "}")
    parent.addWidget(box)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(box)
    layout.setContentsMargins(*([padding] * 4))
    layout.setSpacing(12)
    return layout


class Gallery(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HaeppyComplements Gallery")
        self.resize(1232, 784)
        self.setStyleSheet("Gallery {background:white;}")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        top = panel(root, True, 14, "background:white;border-bottom:1px solid #dbe3ef;")
        label(top, " H ", "background:#2563eb;color:white;font:bold 24px 'Segoe UI';border-radius:7px;")
        label(top, "HaeppyComplements Gallery", "font-size:21px;font-weight:700;")
        top.addStretch()
        label(top, "☼  Claro   ")
        body = QHBoxLayout()
        body.setSpacing(0)
        root.addLayout(body, 1)
        nav = panel(body, padding=18, style="background:#f3f7fc;border-right:1px solid #dbe3ef;")
        nav.parentWidget().setFixedWidth(250)
        search = QLineEdit(placeholderText="Buscar componente")
        search.setStyleSheet("background:white;border:1px solid #ced9e7;border-radius:6px;padding:9px;")
        nav.addWidget(search)
        for title, entries in [("DATOS", ["PowerGrid", "HaeppyTree", "HaeppyTreeGrid"]),
                               ("ENTRADA", ["HaeppySelect", "HaeppyCurrency", "HaeppyPeriod"])]:
            nav.addSpacing(10)
            label(nav, title, "font-size:12px;color:#62748c;font-weight:700;")
            for name in entries:
                selected = name == "PowerGrid"
                item = label(nav, name, "padding:9px 14px;border-radius:6px;" + (
                    "background:#2563eb;color:white;font-weight:600;" if selected else "color:#65748b;"))
                search.textChanged.connect(lambda s, w=item: w.setVisible(s.lower() in w.text().lower()))
        nav.addStretch()
        label(nav, "Prototipo visual   ·   PG-02", "color:#64748b;font-size:13px;")
        main = panel(body, padding=26, style="background:white;")
        label(main, "PowerGrid", "font-size:30px;font-weight:700;")
        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabWidget::pane {border:0;border-top:1px solid #dde5ef;}
            QTabBar::tab {color:#52657e;padding:10px 18px;background:white;}
            QTabBar::tab:selected {color:#2563eb;border-bottom:3px solid #2563eb;font-weight:600;}
        """)
        main.addWidget(tabs, 1)
        preview = QWidget()
        tabs.addTab(preview, "Vista previa")
        build_demo(self, tabs, preview, panel, label)


if __name__ == "__main__":
    app = QApplication([])
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    font = QFont("Segoe UI")
    font.setPixelSize(15)
    app.setFont(font)
    window = Gallery()
    if CAPTURE:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    window.show()
    if CAPTURE:
        def capture():
            app.exit(0 if window.grab().save(str(HERE.with_suffix(".png"))) else 1)
        QTimer.singleShot(350, capture)
    sys.exit(app.exec())
